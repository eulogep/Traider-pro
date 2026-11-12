"""Frontier lab — append-only, hash-chained journal of everything the mission measures.

One JSON line per event; each line carries the hash of the previous one, so a deleted or rewritten line breaks the
chain. A trial is RESERVED before it runs and its result is appended afterwards: a negative result can be neither
erased nor replaced, and re-running the same configuration returns the recorded result instead of a new one.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 64
KINDS = ("reserve", "result", "freeze", "unseal", "deviation", "note")
MAX_CANDIDATES_PER_DATASET = 3   # protocol, section 2


class RegistryError(RuntimeError):
    pass


def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def trial_id(family: str, dataset: str, role: str, params: dict, scenario: str, code: str) -> str:
    """Identity of a trial: the same question asked with the same code is the same trial."""
    return hashlib.sha256(canonical([family, dataset, role, params, scenario, code]).encode()).hexdigest()[:16]


class Registry:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _locked(self):
        with open(self.path.with_suffix(".lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def entries(self) -> list[dict]:
        """Every entry, after checking the chain from the first line to the last."""
        if not self.path.exists():
            return []
        out, prev = [], GENESIS
        for n, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            e = json.loads(line)
            body = {k: e[k] for k in ("seq", "prev", "at", "kind", "body")}
            if e["prev"] != prev or e["seq"] != n or e["hash"] != hashlib.sha256(canonical(body).encode()).hexdigest():
                raise RegistryError(f"registre altéré à la ligne {n} : la chaîne d'empreintes est rompue")
            out.append(e)
            prev = e["hash"]
        return out

    def append(self, kind: str, body: dict, at: str | None = None) -> dict:
        if kind not in KINDS:
            raise RegistryError(f"type d'entrée inconnu : {kind}")
        with self._locked():
            entries = self.entries()
            if kind == "result" and any(e["kind"] == "result" and e["body"]["trial"] == body["trial"] for e in entries):
                raise RegistryError(f"l'essai {body['trial']} a déjà un résultat : il n'est jamais réécrit")
            if kind == "result" and not any(e["kind"] == "reserve" and e["body"]["trial"] == body["trial"] for e in entries):
                raise RegistryError(f"l'essai {body['trial']} n'a pas été réservé avant son exécution")
            if kind == "reserve":
                same = [e for e in entries if e["kind"] == "reserve" and (e["body"]["trial"] == body["trial"] or all(
                    e["body"].get(k) == body.get(k) for k in ("family", "dataset", "role", "params")))]
                if same:
                    raise RegistryError(f"essai déjà réservé ({same[0]['body']['trial']}) : une question ne se compte qu'une fois")
            if kind == "freeze":
                missing = [k for k in ("candidate", "dataset", "family", "fn", "params", "code", "source_trial") if k not in body]
                if missing:
                    raise RegistryError(f"gel incomplet, champs manquants : {', '.join(missing)}")
                if any(e["kind"] == "freeze" and e["body"]["candidate"] == body["candidate"] for e in entries):
                    raise RegistryError(f"le candidat {body['candidate']} est déjà gelé : un gel ne se refait pas")
            if kind == "unseal":
                frozen = next((e["body"] for e in entries if e["kind"] == "freeze" and e["body"]["candidate"] == body.get("candidate")), None)
                if frozen is None:
                    raise RegistryError("descellement refusé : le candidat doit être gelé AVANT l'ouverture d'une période")
                if body.get("dataset") not in [frozen["dataset"], *frozen.get("datasets", [])]:
                    raise RegistryError("descellement refusé : ce candidat n'a pas été gelé pour ce jeu de données")
                opened = [e["body"] for e in entries if e["kind"] == "unseal" and e["body"]["dataset"] == body["dataset"]]
                if any(o["candidate"] == body["candidate"] and o["role"] == body["role"] for o in opened):
                    raise RegistryError("descellement refusé : un seul passage par candidat et par période")
                if len({o["candidate"] for o in opened} | {body["candidate"]}) > MAX_CANDIDATES_PER_DATASET:
                    raise RegistryError(f"descellement refusé : au plus {MAX_CANDIDATES_PER_DATASET} candidats par jeu de données pour toute la mission")
            e = {"seq": len(entries) + 1, "prev": entries[-1]["hash"] if entries else GENESIS,
                 "at": at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": kind, "body": body}
            e["hash"] = hashlib.sha256(canonical(e).encode()).hexdigest()
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(canonical(e) + "\n")
            return e

    # ---- reading ----
    def result(self, trial: str) -> dict | None:
        return next((e["body"] for e in self.entries() if e["kind"] == "result" and e["body"]["trial"] == trial), None)

    def trials(self, dataset: str | None = None, role: str | None = None, family: str | None = None) -> list[dict]:
        """Reserved trials joined with their result (None while pending), in reservation order."""
        entries = self.entries()
        results = {e["body"]["trial"]: e["body"] for e in entries if e["kind"] == "result"}
        out = []
        for e in entries:
            b = e["body"]
            if e["kind"] != "reserve" or (dataset and b["dataset"] != dataset) or (role and b["role"] != role) or (family and b["family"] != family):
                continue
            out.append({**b, "reserved_at": e["at"], "result": results.get(b["trial"])})
        return out

    def unsealed(self, dataset: str, role: str) -> list[str]:
        """Candidates for which this sealed period has been opened."""
        return [e["body"]["candidate"] for e in self.entries() if e["kind"] == "unseal" and e["body"]["dataset"] == dataset and e["body"]["role"] == role]

    def frozen(self, candidate: str) -> dict | None:
        return next((e["body"] for e in self.entries() if e["kind"] == "freeze" and e["body"]["candidate"] == candidate), None)
