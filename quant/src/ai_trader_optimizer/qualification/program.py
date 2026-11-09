"""Fail-closed, multi-instrument research inventory and verifiable run reviews.

Source documents are declarations, never independent statistical proof. Hashes detect local
changes, not authenticity. This module cannot open a reserved period or authorise an order.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..backtest.models import BacktestConfig
from ..data.models import canonical_bytes
from ..storage import LabCatalog
from ..storage.integrity import canonical_json

ROOT = Path(__file__).resolve().parents[4]
FORMAT = "ato-qualification/1"
POLICY = "research-gates/1"
MAX_SOURCE_BYTES = 1_000_000


class QualificationError(ValueError):
    pass


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    path: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    role: Literal["protocol", "closure", "implementation", "operational"]

    @field_validator("path")
    @classmethod
    def safe_path(cls, value: str) -> str:
        p = Path(value)
        if (p.is_absolute() or ".." in p.parts or "\\" in value or str(p) != value
                or p.suffix not in {".md", ".mq5", ".mqh", ".yaml"}
                or not value.startswith(("mt5/", "quant/strategies/", "docs/knowledge/sources/"))):
            raise ValueError("source hors des documents et sources autorisés")
        return value


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{1,79}$")
    name: str = Field(min_length=1, max_length=160)
    symbol: str = Field(pattern=r"^[A-Z0-9][A-Z0-9._-]{1,19}$")
    asset_class: Literal["metal", "forex", "index", "crypto"]
    declaration: Literal["illustrative", "rejected", "proposed", "operational_only", "unresearched"]
    strategy_key: str | None = None
    conclusion: str = Field(min_length=1, max_length=1500)
    next_action: str = Field(min_length=1, max_length=1500)
    open_questions: list[str] = Field(default_factory=list, max_length=20)
    sources: list[Source] = Field(default_factory=list, max_length=10)


class Program(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    format: Literal["ato-program/1"]
    as_of: Literal["2026-11-11"]
    target_date: Literal["2026-11-25"]
    candidates: list[Candidate] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [c.id for c in self.candidates]
        if len(ids) != len(set(ids)):
            raise ValueError("identifiants candidats dupliqués")
        return self


def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _spec(root: Path) -> Program:
    try:
        return Program.model_validate_json((root / "quant/program/candidates.v1.json").read_bytes())
    except (OSError, ValueError) as exc:
        raise QualificationError("Registre de recherche absent ou invalide.") from exc


def _sources(candidate: Candidate, root: Path) -> list[dict]:
    out = []
    for s in candidate.sources:
        path = root / s.path
        status = "verified"
        actual = None
        # Reject even an in-tree symlink: evidence must be ordinary versionable files.
        try:
            if any(p.is_symlink() for p in (path, *path.parents) if p != root.parent):
                status = "refused"
            elif not path.resolve().is_relative_to(root.resolve()) or path.stat().st_size > MAX_SOURCE_BYTES:
                status = "refused"
            else:
                actual = _digest(path.read_bytes())
                if actual != s.sha256:
                    status = "changed"
        except OSError:
            status = "missing"
        out.append({**s.model_dump(), "status": status, "actual_sha256": actual})
    return out


def build_program(root: Path = ROOT) -> dict:
    spec = _spec(root)
    identity = spec.model_dump(mode="json")
    candidates = []
    for c in spec.candidates:
        sources = _sources(c, root)
        intact = bool(sources) and all(s["status"] == "verified" for s in sources)
        status = c.declaration if intact else "evidence_refused"
        if c.declaration == "unresearched" and not sources:
            status = "unresearched"
        candidates.append({**c.model_dump(), "sources": sources, "status": status,
                           "source_integrity": intact, "live_eligible": False})
    return {"format": spec.format, "program_id": _digest(canonical_json(identity)), "policy": POLICY,
            "as_of": spec.as_of, "target_date": spec.target_date, "candidates": candidates,
            "live_eligible": False,
            "scope": "Inventaire multi-actifs et revue technique ; aucune sélection rentable ni autorisation d'ordre.",
            "limitations": [
                "Les conclusions documentaires sont déclarées et datées ; un hash ne les prouve pas.",
                "Un backtest isolé ne prouve ni hors-échantillon, ni robustesse, ni exploitabilité.",
                "Le verdict statistique du module research reste expérimental, non validé pour sélectionner du capital.",
                "Pas de portefeuille multi-actifs, de marge ni de conversion de devises dans cet incrément.",
            ],
            "reserved_periods": [
                {"period": "2017-2019", "role": "sélection réservée", "access": "fermé sans décision spécifique"},
                {"period": "2015-2016", "role": "validation réservée", "access": "fermé sans décision spécifique"},
                {"period": "2020-2024", "role": "répétition déjà consultée", "access": "ne peut pas valider"},
            ]}


def assess_run(cat: LabCatalog, candidate_id: str, run_id: str, root: Path = ROOT) -> dict:
    board = build_program(root)
    candidate = next((c for c in board["candidates"] if c["id"] == candidate_id), None)
    if candidate is None:
        raise QualificationError("Candidat inconnu.")
    run = cat.load_run(run_id)  # verifies every financial artefact and its consistency
    dataset = cat.load_dataset(run.manifest["dataset"]["dataset_id"])
    man = run.manifest
    config = BacktestConfig.model_validate(man["config"])
    # Exact symbol: a broker suffix is a different instrument until explicitly registered.
    compatible = (candidate["symbol"] == dataset.meta.symbol == config.contract.symbol
                  and candidate["strategy_key"] == man["strategy"]["key"])
    contract_problems = config.contract.problems(config.account_currency)
    currency_ok = config.contract.quote_currency == config.account_currency
    historical = dataset.meta.kind.value == "historical"
    declared_only = candidate["declaration"] in {"illustrative", "proposed", "rejected", "unresearched"}

    def gate(code, status, detail):
        return {"code": code, "status": status, "detail": detail}

    gates = [
        gate("source_integrity", "pass" if candidate["source_integrity"] else "blocked",
             "Documents comparés aux SHA-256 du registre ; ce contrôle ne prouve pas leurs conclusions."),
        gate("artifacts", "pass", "Run et données relus et vérifiés ; empreinte des données complètes incluse."),
        gate("identity", "pass" if compatible else "blocked",
             "Le symbole exact, le contrat et la clé versionnée doivent correspondre au candidat."),
        gate("contract", "pass" if not contract_problems and currency_ok else "blocked",
             "Contrat cohérent, devise de cotation égale au compte ; source du contrat encore déclarative."),
        gate("historical", "pass" if historical else "blocked",
             "Historique déclaré par l'utilisateur ; origine non certifiée." if historical
             else "Données synthétiques : contrôle technique uniquement."),
        gate("hypothesis", "blocked" if declared_only else "not_validated",
             candidate["conclusion"]),
        gate("execution_costs", "not_validated", "Les coûts du manifeste sont des hypothèses ; aucun rapprochement courtier démontré ici."),
        gate("out_of_sample", "not_validated", "Un run n'établit pas la séparation sélection / validation / final prospectif."),
        gate("statistics", "not_validated", "Méthode expérimentale : aucun EDGE n'est une autorisation de sélection."),
        gate("operational", "not_validated", "Robot, tests natifs, suivi prospectif et revue indépendante requis pour cette version et cet actif."),
    ]
    technical = all(g["status"] == "pass" for g in gates[:4])
    body = {"format": FORMAT, "policy": POLICY, "program_id": board["program_id"],
            "candidate_id": candidate_id, "run_id": run_id,
            "candidate_sources": candidate["sources"], "dataset_id": dataset.meta.dataset_id,
            "dataset_sha256": _digest(canonical_bytes(dataset.bars)), "result_hash": man["result_hash"],
            "strategy_key": man["strategy"]["key"], "config": man["config"],
            "engine_version": man["engine_version"], "code_hash": man["code_hash"],
            "evaluation_window": man["evaluation_window"], "symbol": dataset.meta.symbol,
            "account_currency": config.account_currency, "data_kind": dataset.meta.kind.value,
            "metrics": run.metrics, "gates": gates,
            "technical_status": "verified" if technical else "blocked",
            "selection_status": "not_validated", "live_eligible": False,
            "next_action": candidate["next_action"]}
    return {"review_id": _digest(canonical_json(body)), "review": body}


def publish_review(cat: LabCatalog, candidate_id: str, run_id: str, root: Path = ROOT) -> dict:
    receipt = assess_run(cat, candidate_id, run_id, root)
    folder = cat.root / "qualifications"
    folder.mkdir(exist_ok=True)
    path = folder / f"{receipt['review_id']}.json"
    raw = canonical_json(receipt)
    fd, name = tempfile.mkstemp(prefix=".staging-", dir=folder)
    staging = Path(name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
            fh.flush()
            os.fsync(fh.fileno())
        staging.chmod(0o444)
        try:
            os.link(staging, path)  # atomic create-only publication, concurrent identical writes are harmless
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != raw:
                raise QualificationError("Revue déjà publiée avec un contenu différent ou altéré.") from None
    finally:
        staging.unlink(missing_ok=True)
    return load_review(cat, receipt["review_id"], root)


def load_review(cat: LabCatalog, review_id: str, root: Path = ROOT) -> dict:
    if not re.fullmatch(r"[0-9a-f]{64}", review_id):
        raise QualificationError("Identifiant de revue invalide.")
    path = cat.root / "qualifications" / f"{review_id}.json"
    try:
        if path.is_symlink():
            raise ValueError("symlink")
        raw = path.read_bytes()
        receipt = json.loads(raw)
        if receipt["review_id"] != review_id or _digest(canonical_json(receipt["review"])) != review_id:
            raise ValueError("hash")
        if canonical_json(receipt) != raw:
            raise ValueError("canonical")
        body = receipt["review"]
        expected = assess_run(cat, body["candidate_id"], body["run_id"], root)
        if expected != receipt:
            raise ValueError("inputs or policy changed")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise QualificationError("Revue absente, altérée ou périmée : refaire la revue depuis les preuves intactes.") from exc
    return receipt
