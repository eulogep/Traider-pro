#!/usr/bin/env python3
"""Bibliothèque de recherche en trading : import, index, recherche, doublons, intégrité. Bibliothèque standard seulement.

    python3 trading-research-library/tools/library.py add --file T.txt --title "…" [--url U] [--shared-by X] [--author Y] [--media V.mp4]
    python3 trading-research-library/tools/library.py add --url https://github.com/o/r --title "…" --type repository
    python3 trading-research-library/tools/library.py dupes --file T.txt          # doublon exact (empreinte) et concepts proches
    python3 trading-research-library/tools/library.py validate RL-0012 --category strategies --priority P2 --utility moyenne --module moteur_backtest --reason "…" --utility-reason "…"
    python3 trading-research-library/tools/library.py assess RL-0002 [--priority P3] [--utility faible] [--module …] --reason "…"   # réévaluation, historique conservé
    python3 trading-research-library/tools/library.py status RL-0002 formalisé [--experiment EXP-0008]
    python3 trading-research-library/tools/library.py link RL-0002 EXP-0008        # rattache sans changer le statut
    python3 trading-research-library/tools/library.py search [--category C] [--market M] [--priority P] [--utility U] [--module M] [--status S] [--concept C] [--text T]
    python3 trading-research-library/tools/library.py verify                      # intégrité : empreintes, liens, statuts, INDEX.md à jour
    python3 trading-research-library/tools/library.py render                      # régénère INDEX.md depuis catalog.json

Règles :
- L'import lit du TEXTE seulement. Il n'exécute jamais un fichier importé et refuse les exécutables et les binaires.
  Un lien est enregistré tel quel : rien n'est téléchargé.
- Une source importée est copiée dans sources/<id>/, en lecture seule, avec son empreinte SHA-256. Elle ne change plus.
- Catégorie et priorité ne sont que des PROPOSITIONS : une personne les valide. Une performance annoncée n'augmente
  jamais une priorité ; elle est listée comme affirmation non vérifiée.
- Deux évaluations distinctes : la PRIORITÉ de recherche (P1-P4, l'idée vaut-elle un test ?) et l'UTILITÉ TECHNIQUE
  (élevée / moyenne / faible / nulle : que peut en reprendre le code d'AI Trader Optimizer ?). L'utilité n'est jamais
  proposée automatiquement : une personne la fixe, avec sa raison et les modules concernés.
- Aucun statut retenu / rejeté / inconclusif sans expérience enregistrée qui porte un résultat. Rien n'est jamais
  validé automatiquement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
from datetime import date
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent
TEXT_SUFFIXES = {".txt", ".md", ".vtt", ".srt", ".json", ".csv"}
REFUSED_SUFFIXES = {".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".ts", ".exe", ".ex5", ".ex4", ".mq5", ".mq4", ".dll", ".so", ".dylib",
                    ".bat", ".cmd", ".ps1", ".jar", ".app", ".pkg", ".dmg", ".command", ".scpt", ".html", ".htm"}
MAX_BYTES = 1_000_000
DRAFT_MARK = "<!-- BROUILLON : à relire et compléter par une personne avant validation -->"
INDEX_FIELDS = ("id", "title", "source_url", "author", "shared_by", "added", "category", "secondary", "markets", "topic", "priority", "utility", "status", "fiche")


class LibraryError(Exception):
    pass


# ---------- stockage ----------
def load(root: Path, name: str) -> dict:
    return json.loads((root / name).read_text(encoding="utf-8"))


def save_catalog(root: Path, catalog: dict) -> None:
    tmp = root / "catalog.json.tmp"
    tmp.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, root / "catalog.json")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def all_ids(root: Path, catalog: dict) -> set[str]:
    ids = {r["id"] for r in catalog["resources"]}
    ids |= {p.stem for p in (root / "00_INBOX").glob("RL-*.json")}
    return ids


def next_id(root: Path, catalog: dict) -> str:
    numbers = [int(i.split("-")[1]) for i in all_ids(root, catalog)]
    return f"RL-{max(numbers, default=0) + 1:04d}"


# ---------- lecture prudente d'une source ----------
def read_text_source(path: Path) -> str:
    """Text only: refuses executables, binaries and oversized files. Nothing is ever run."""
    if not path.is_file() or path.is_symlink():
        raise LibraryError(f"pas un fichier ordinaire : {path}")
    suffix = path.suffix.lower()
    if suffix in REFUSED_SUFFIXES or suffix not in TEXT_SUFFIXES:
        raise LibraryError(f"type refusé ({suffix or 'sans extension'}) : seuls {sorted(TEXT_SUFFIXES)} sont importés, jamais un exécutable")
    if path.stat().st_size > MAX_BYTES:
        raise LibraryError(f"fichier trop gros ({path.stat().st_size} octets, limite {MAX_BYTES})")
    data = path.read_bytes()
    if b"\x00" in data:
        raise LibraryError("contenu binaire refusé")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LibraryError("fichier non UTF-8 : convertir en texte avant import") from exc


# ---------- propositions ----------
def _has(text: str, word: str) -> bool:
    w = word.lower()
    if len(w.strip()) <= 4:
        return re.search(rf"(?<![\w]){re.escape(w.strip())}(?![\w])", text) is not None
    return w in text


def hits(text: str, words: list[str]) -> list[str]:
    low = text.lower()
    return [w for w in words if _has(low, w)]


def unverified_claims(text: str, taxonomy: dict) -> list[str]:
    """Sentences that announce a performance. Listed for the fiche, never used to raise a priority."""
    sentences = re.split(r"(?<=[.!?])\s+|\n", re.sub(r"\[\d\d:\d\d\.\d - \d\d:\d\d\.\d\]\s*", "", text))
    out = []
    for s in sentences:
        if any(re.search(p, s, re.I) for p in taxonomy["claim_patterns"]):
            s = s.strip()
            if s and s not in out:
                out.append(s)
    return out


def propose(text: str, taxonomy: dict, catalog: dict) -> dict:
    """Category, markets, concepts and a priority to be CONFIRMED by a person, with the reasons."""
    scores = {c: len(hits(text, d["keywords"])) for c, d in taxonomy["categories"].items()}
    category = max(scores, key=lambda c: (scores[c], c == "strategies"))
    secondary = [c for c, s in sorted(scores.items(), key=lambda kv: -kv[1]) if s and c != category][:2]
    markets = [m for m, words in taxonomy["markets"].items() if hits(text, words)]
    concepts = [c for c, d in taxonomy["concepts"].items() if len(hits(text, d["keywords"])) >= 2]
    rules = hits(text, taxonomy["rule_signals"])
    promo = hits(text, taxonomy["promotion_signals"])
    claims = unverified_claims(text, taxonomy)
    reasons = []
    if len(rules) >= 3:
        priority = "P2"
        reasons.append(f"règles explicites détectées ({', '.join(rules[:5])}) : formalisation possible")
    elif rules:
        priority = "P3"
        reasons.append("quelques éléments de règle, insuffisants pour coder")
    else:
        priority = "P4"
        reasons.append("aucune règle d'entrée ou de sortie exploitable")
    if promo and len(rules) < 3:
        priority = "P4"
        reasons.append(f"contenu surtout promotionnel ({', '.join(promo[:4])})")
    tested = [e["id"] for e in catalog.get("experiments", []) if set(e.get("concepts", [])) & set(concepts) and e.get("status") in taxonomy["final_statuses"]]
    if tested:
        reasons.append(f"concept déjà testé : {', '.join(tested)} ; relire ces résultats avant toute nouvelle expérience")
    if claims:
        reasons.append(f"{len(claims)} affirmation(s) de performance non vérifiée(s) : aucun effet sur la priorité")
    return {"category": category, "secondary": secondary, "markets": markets or ["inconnu"], "concepts": concepts,
            "priority": priority, "reasons": reasons, "claims_unverified": claims, "rule_signals": rules, "promotion_signals": promo}


# ---------- doublons ----------
def duplicates(root: Path, text: str | None, digest: str | None, url: str | None, taxonomy: dict) -> dict:
    catalog = load(root, "catalog.json")
    entries = list(catalog["resources"]) + [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "00_INBOX").glob("RL-*.json"))]
    exact = [e["id"] for e in entries if (digest and (e.get("source") or {}).get("sha256") == digest) or (url and e.get("source_url") == url)]
    concepts = [c for c, d in taxonomy["concepts"].items() if text and len(hits(text, d["keywords"])) >= 2]
    related = sorted({e["id"] for e in entries for c in e.get("concepts", []) if c in concepts} - set(exact))
    return {"exact": exact, "concepts": concepts, "related": related}


# ---------- import ----------
def add(root: Path, *, title: str, file: Path | None = None, url: str | None = None, kind: str = "transcription", author: str = "inconnu",
        shared_by: str = "inconnu", media: list[Path] | None = None, today: str | None = None) -> dict:
    if not file and not url:
        raise LibraryError("donner --file ou --url")
    taxonomy, catalog = load(root, "taxonomy.json"), load(root, "catalog.json")
    text, digest = None, None
    if file:
        text = read_text_source(file)
        digest = sha256_of(file)
    dup = duplicates(root, text, digest, url if not file else None, taxonomy)
    if dup["exact"]:
        raise LibraryError(f"doublon exact de {', '.join(dup['exact'])} : rien n'est importé")
    rid = next_id(root, catalog)
    source = None
    if file:
        target = root / "sources" / rid / f"source{file.suffix.lower()}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)
        os.chmod(target, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)  # immuable : lecture seule
        if sha256_of(target) != digest:
            raise LibraryError("copie altérée : empreinte différente")
        source = {"path": f"sources/{rid}/{target.name}", "sha256": digest, "bytes": target.stat().st_size, "original_name": file.name}
    media_records = []
    for m in media or []:
        if not m.is_file():
            raise LibraryError(f"média absent : {m}")
        media_records.append({"original_name": m.name, "sha256": sha256_of(m), "bytes": m.stat().st_size, "stored": False})  # empreinte seulement : jamais copié ni ouvert
    proposal = propose(text or f"{title} {url or ''}", taxonomy, catalog)
    entry = {"id": rid, "title": title, "type": kind, "source_url": url or "inconnu", "author": author, "shared_by": shared_by,
             "added": today or date.today().isoformat(), "category": None, "secondary": proposal["secondary"], "markets": proposal["markets"],
             "topic": "à préciser", "concepts": proposal["concepts"], "priority": None, "priority_reason": None, "status": "nouveau",
             "fiche": f"00_INBOX/{rid}.md", "source": source, "media": media_records, "claims_unverified": proposal["claims_unverified"],
             "experiments": [], "proposal": proposal, "duplicates": dup}
    (root / "00_INBOX").mkdir(exist_ok=True)
    (root / "00_INBOX" / f"{rid}.json").write_text(json.dumps(entry, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (root / "00_INBOX" / f"{rid}.md").write_text(draft_fiche(entry, text), encoding="utf-8")
    return entry


def draft_fiche(e: dict, text: str | None) -> str:
    p = e["proposal"]
    claims = "\n".join(f"- « {c} » — **annoncé, non vérifié**" for c in e["claims_unverified"]) or "- aucune"
    dup = e["duplicates"]
    links = ", ".join(dup["related"]) or "aucune"
    src = f"`{e['source']['path']}`, SHA-256 `{e['source']['sha256']}`" if e["source"] else "lien seulement : contenu non importé"
    unknown = "**INCONNU** (non présent dans la source)"
    sections = [
        ("1. Identification de la source", f"- Type : {e['type']}\n- Lien : {e['source_url']}\n- Auteur : {e['author']}\n- Partagée par : {e['shared_by']}\n- Ajout : {e['added']}\n- Source conservée : {src}"),
        ("2. Résumé fidèle", "À rédiger depuis la source, sans rien ajouter."),
        ("3. Explication technique", "À rédiger."),
        ("4. Conditions d'entrée et de sortie", f"Entrée : {unknown}\nSortie : {unknown}\nSignaux de règle repérés : {', '.join(p['rule_signals']) or 'aucun'}"),
        ("5. Marchés et temporalités", f"Marchés proposés : {', '.join(e['markets'])}. Temporalité : {unknown}"),
        ("6. Gestion du risque présentée", unknown),
        ("7. Performances annoncées et résultats vérifiés", f"Annoncées (extraites automatiquement) :\n{claims}\n\nVérifiées : **aucune**."),
        ("8. Hypothèses implicites et informations manquantes", "À rédiger."),
        ("9. Mise en œuvre possible dans AI Trader Optimizer", "À rédiger.\n\n**Utilité technique : à évaluer** (élevée / moyenne / faible / nulle), avec les modules concernés et la raison. Elle est distincte de la priorité."),
        ("10. Difficulté de développement", "À évaluer."),
        ("11. Risques techniques et financiers", "À évaluer."),
        ("12. Expériences nécessaires", "Aucune expérience tant que la fiche n'est pas formalisée (`06_EXPERIMENTS/README.md`)."),
        ("13. Priorité argumentée", f"Proposition automatique : **{p['priority']}**, à confirmer.\n" + "\n".join(f"- {r}" for r in p["reasons"])),
        ("14. Liens", f"Concepts : {', '.join(e['concepts']) or 'aucun'}. Ressources proches : {links}."),
    ]
    body = "\n\n".join(f"## {h}\n{t}" for h, t in sections)
    return f"# {e['id']} — {e['title']}\n\n{DRAFT_MARK}\n\n**Statut : nouveau. Priorité : non validée. Utilité technique : non évaluée.** Une priorité ne prouve aucune performance.\n\n{body}\n"


# ---------- validation et statuts ----------
def _check_utility(taxonomy: dict, utility: str | None, modules: list[str] | None) -> None:
    if utility is not None and utility not in taxonomy["utility_levels"]:
        raise LibraryError(f"utilité inconnue : {utility} ({' / '.join(taxonomy['utility_levels'])})")
    for m in modules or []:
        if m not in taxonomy["modules"]:
            raise LibraryError(f"module inconnu : {m} ({', '.join(taxonomy['modules'])})")


def validate(root: Path, rid: str, *, category: str, priority: str, utility: str, utility_reason: str, modules: list[str] | None = None,
             status: str = "analysé", reason: str | None = None, markets: list[str] | None = None, topic: str | None = None) -> dict:
    taxonomy, catalog = load(root, "taxonomy.json"), load(root, "catalog.json")
    entry_path, fiche_path = root / "00_INBOX" / f"{rid}.json", root / "00_INBOX" / f"{rid}.md"
    if not entry_path.exists():
        raise LibraryError(f"{rid} n'est pas dans l'inbox")
    if category not in taxonomy["categories"]:
        raise LibraryError(f"catégorie inconnue : {category}")
    if priority not in taxonomy["priorities"]:
        raise LibraryError(f"priorité inconnue : {priority}")
    _check_utility(taxonomy, utility, modules)
    if not (utility_reason or "").strip():
        raise LibraryError("l'utilité technique exige une raison écrite (--utility-reason)")
    if status not in ("nouveau", "analysé"):
        raise LibraryError("à la validation, le statut est nouveau ou analysé : la suite passe par `status`, avec ses preuves")
    fiche = fiche_path.read_text(encoding="utf-8")
    if DRAFT_MARK in fiche:
        raise LibraryError("la fiche est encore un brouillon : la relire, la compléter et retirer la marque BROUILLON")
    entry = json.loads(entry_path.read_text(encoding="utf-8"))
    folder = taxonomy["categories"][category]["folder"]
    dest = root / folder / f"{rid}.md"
    dest.write_text(fiche, encoding="utf-8")
    entry.update({"category": category, "priority": priority, "priority_reason": reason or "; ".join(entry["proposal"]["reasons"]),
                  "utility": utility, "utility_modules": modules or [], "utility_reason": utility_reason, "status": status,
                  "fiche": f"{folder}/{rid}.md"})
    if markets:
        entry["markets"] = markets
    if topic:
        entry["topic"] = topic
    entry.pop("proposal", None)
    entry.pop("duplicates", None)
    catalog["resources"].append(entry)
    for c in entry["concepts"]:
        concept = next((x for x in catalog["concepts"] if x["id"] == c), None)
        if concept and rid not in concept["resources"]:
            concept["resources"].append(rid)
    save_catalog(root, catalog)
    entry_path.unlink()
    fiche_path.unlink()
    render(root)
    return entry


def assess(root: Path, rid: str, *, reason: str, priority: str | None = None, utility: str | None = None, modules: list[str] | None = None,
           today: str | None = None) -> dict:
    """Re-assess priority and/or technical utility. The previous assessment is kept in `assessment_history`; the status never moves."""
    taxonomy, catalog = load(root, "taxonomy.json"), load(root, "catalog.json")
    entry = next((r for r in catalog["resources"] if r["id"] == rid), None)
    if entry is None:
        raise LibraryError(f"{rid} absent de l'index")
    if not (reason or "").strip():
        raise LibraryError("une réévaluation exige une raison écrite (--reason)")
    if priority is None and utility is None and modules is None:
        raise LibraryError("rien à réévaluer : donner --priority, --utility ou --module")
    if priority is not None and priority not in taxonomy["priorities"]:
        raise LibraryError(f"priorité inconnue : {priority}")
    _check_utility(taxonomy, utility, modules)
    entry.setdefault("assessment_history", []).append(
        {"until": today or date.today().isoformat(), "priority": entry["priority"], "priority_reason": entry["priority_reason"],
         "utility": entry.get("utility"), "utility_modules": entry.get("utility_modules", []), "utility_reason": entry.get("utility_reason")})
    if priority is not None:
        entry["priority"], entry["priority_reason"] = priority, reason
    if utility is not None or modules is not None:
        entry["utility"] = utility or entry.get("utility")
        entry["utility_modules"] = modules if modules is not None else entry.get("utility_modules", [])
        entry["utility_reason"] = reason
    save_catalog(root, catalog)
    render(root)
    return entry


ORDER = ["nouveau", "analysé", "formalisé", "prêt_à_tester", "testé"]


def set_status(root: Path, rid: str, new: str, experiment: str | None = None) -> dict:
    taxonomy, catalog = load(root, "taxonomy.json"), load(root, "catalog.json")
    entry = next((r for r in catalog["resources"] if r["id"] == rid), None)
    if entry is None:
        raise LibraryError(f"{rid} absent de l'index")
    if new not in taxonomy["statuses"]:
        raise LibraryError(f"statut inconnu : {new}")
    if experiment:
        exp = next((x for x in catalog["experiments"] if x["id"] == experiment), None)
        if exp is None:
            raise LibraryError(f"expérience inconnue : {experiment}")
        if experiment not in entry["experiments"]:
            entry["experiments"].append(experiment)
        if rid not in exp["resources"]:
            exp["resources"].append(rid)
    old = entry["status"]
    if old in taxonomy["final_statuses"]:
        raise LibraryError(f"{rid} est {old} : un verdict n'est jamais réécrit. Une variante est une nouvelle ressource ou une nouvelle expérience")
    if new in ORDER and old in ORDER and ORDER.index(new) != ORDER.index(old) + 1:
        raise LibraryError(f"transition {old} → {new} refusée : une étape à la fois ({' → '.join(ORDER)})")
    linked = [x for x in catalog["experiments"] if x["id"] in entry["experiments"]]
    if new in ("prêt_à_tester", "testé") and not linked:
        raise LibraryError(f"{new} exige une expérience enregistrée avec son protocole (`--experiment EXP-…`)")
    if new in taxonomy["final_statuses"]:
        decided = [x for x in linked if x.get("status") == new and x.get("result")]
        if old != "testé" or not decided:
            raise LibraryError(f"{new} exige le statut testé et une expérience au verdict {new} avec son résultat : rien n'est validé sans test")
    entry["status"] = new
    save_catalog(root, catalog)
    render(root)
    return entry


def link(root: Path, rid: str, experiment: str) -> dict:
    """Attach a resource to an experiment without changing any status."""
    catalog = load(root, "catalog.json")
    entry = next((r for r in catalog["resources"] if r["id"] == rid), None)
    exp = next((x for x in catalog["experiments"] if x["id"] == experiment), None)
    if entry is None or exp is None:
        raise LibraryError(f"inconnu : {rid if entry is None else experiment}")
    if experiment not in entry["experiments"]:
        entry["experiments"].append(experiment)
    if rid not in exp["resources"]:
        exp["resources"].append(rid)
    save_catalog(root, catalog)
    render(root)
    return entry


# ---------- recherche et index ----------
def search(root: Path, *, category=None, market=None, priority=None, utility=None, module=None, status=None, concept=None, text=None) -> list[dict]:
    out = []
    for r in load(root, "catalog.json")["resources"]:
        if category and category not in [r["category"], *r.get("secondary", [])]:
            continue
        if market and market not in r["markets"]:
            continue
        if priority and r["priority"] != priority:
            continue
        if utility and r.get("utility") != utility:
            continue
        if module and module not in r.get("utility_modules", []):
            continue
        if status and r["status"] != status:
            continue
        if concept and concept not in r.get("concepts", []):
            continue
        if text and text.lower() not in json.dumps(r, ensure_ascii=False).lower():
            continue
        out.append(r)
    return out


def _cell(v) -> str:
    if v is None:
        return "—"
    if isinstance(v, list):
        return ", ".join(v) or "—"
    return str(v).replace("|", "\\|")


def render_text(root: Path) -> str:
    catalog, taxonomy = load(root, "catalog.json"), load(root, "taxonomy.json")
    res = sorted(catalog["resources"], key=lambda r: r["id"])
    lines = ["# Index de la bibliothèque de recherche", "",
             "**Généré par `tools/library.py render` depuis `catalog.json` : ne pas éditer à la main.** Une priorité n'est jamais une preuve de performance. Les performances citées dans les fiches sont annoncées par leurs auteurs, non vérifiées sauf mention contraire.", "",
             "**Deux évaluations distinctes.** La priorité (P1-P4) dit si l'idée vaut un test. L'utilité technique dit ce que le code d'AI Trader Optimizer peut en reprendre, que la stratégie marche ou non.", "",
             "| Id | Titre | Source | Auteur | Partagé par | Ajout | Catégorie | Secondaires | Marchés | Stratégie ou technologie | Priorité | Utilité technique | Statut | Fiche |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        link = f"[fiche]({r['fiche']})" if r["fiche"] else "—"
        url = r["source_url"] if r["source_url"].startswith("http") else r["source_url"]
        lines.append("| " + " | ".join([r["id"], _cell(r["title"]), _cell(url), _cell(r["author"]), _cell(r["shared_by"]), r["added"], _cell(r["category"]),
                                        _cell(r.get("secondary")), _cell(r["markets"]), _cell(r["topic"]), _cell(r["priority"]), _cell(r.get("utility")), _cell(r["status"]), link]) + " |")
    lines += ["", "## Par priorité"]
    for p, label in taxonomy["priorities"].items():
        ids = [r["id"] for r in res if r["priority"] == p]
        lines.append(f"- **{p}** ({label}) : {', '.join(ids) or 'aucune'}")
    lines += ["", "## Par utilité technique"]
    for u, label in taxonomy["utility_levels"].items():
        rows = [f"{r['id']} ({', '.join(r.get('utility_modules', [])) or 'aucun module'})" for r in res if r.get("utility") == u]
        lines.append(f"- **{u}** ({label}) : {'; '.join(rows) or 'aucune'}")
    lines += ["", "## Par statut"]
    for s in taxonomy["statuses"]:
        ids = [r["id"] for r in res if r["status"] == s]
        if ids:
            lines.append(f"- **{s}** : {', '.join(ids)}")
    lines += ["", "## Concepts communs"]
    for c in sorted(catalog["concepts"], key=lambda c: c["id"]):
        lines.append(f"- [{c['id']}]({c['fiche']}) — {c['name']} : {', '.join(sorted(c['resources'])) or 'aucune ressource'}")
    lines += ["", "## Expériences"]
    for x in sorted(catalog["experiments"], key=lambda x: x["id"]):
        lines.append(f"- [{x['id']}]({x['fiche']}) — {x['title']} : **{x['status']}**" + (f" — {x['result']}" if x.get("result") else ""))
    inbox = sorted(p.stem for p in (root / "00_INBOX").glob("RL-*.json"))
    lines += ["", f"## En attente de validation (00_INBOX) : {', '.join(inbox) or 'aucune'}", ""]
    return "\n".join(lines)


def render(root: Path) -> None:
    (root / "INDEX.md").write_text(render_text(root), encoding="utf-8")


# ---------- intégrité ----------
def verify(root: Path) -> list[str]:
    """Problems found; empty means the library is consistent. A source not published in git is reported, not failed."""
    problems, notes = [], []
    taxonomy, catalog = load(root, "taxonomy.json"), load(root, "catalog.json")
    ids = [r["id"] for r in catalog["resources"]]
    if len(ids) != len(set(ids)):
        problems.append("identifiants en double dans catalog.json")
    concept_ids = {c["id"] for c in catalog["concepts"]}
    exp_ids = {x["id"] for x in catalog["experiments"]}
    for c in catalog["concepts"]:
        if c["id"] not in taxonomy["concepts"]:
            problems.append(f"{c['id']} : concept absent de taxonomy.json")
        if not (root / c["fiche"]).exists():
            problems.append(f"{c['id']} : fiche absente {c['fiche']}")
        for rid in c["resources"]:
            if rid not in ids:
                problems.append(f"{c['id']} : ressource inconnue {rid}")
    for x in catalog["experiments"]:
        if x["status"] not in taxonomy["experiment_statuses"]:
            problems.append(f"{x['id']} : statut d'expérience invalide {x['status']}")
        if not (root / x["fiche"]).exists():
            problems.append(f"{x['id']} : fiche absente {x['fiche']}")
        if x["status"] in taxonomy["final_statuses"] and not x.get("result"):
            problems.append(f"{x['id']} : verdict sans résultat")
        for key in ("code_version", "markets", "periods", "costs", "metrics"):
            if not x.get(key):
                problems.append(f"{x['id']} : champ {key} manquant")
    for r in catalog["resources"]:
        rid = r["id"]
        if not re.fullmatch(r"RL-\d{4}", rid):
            problems.append(f"{rid} : identifiant invalide")
        if r["category"] not in taxonomy["categories"]:
            problems.append(f"{rid} : catégorie invalide {r['category']}")
        if r["priority"] not in taxonomy["priorities"]:
            problems.append(f"{rid} : priorité invalide {r['priority']}")
        if r["status"] not in taxonomy["statuses"]:
            problems.append(f"{rid} : statut invalide {r['status']}")
        if r.get("utility") not in taxonomy["utility_levels"]:
            problems.append(f"{rid} : utilité technique invalide ou absente {r.get('utility')}")
        elif not (r.get("utility_reason") or "").strip():
            problems.append(f"{rid} : utilité technique sans raison écrite")
        for m in r.get("utility_modules", []):
            if m not in taxonomy["modules"]:
                problems.append(f"{rid} : module inconnu {m}")
        if r["status"] in taxonomy["final_statuses"] + ["testé", "prêt_à_tester"] and not r["experiments"]:
            problems.append(f"{rid} : statut {r['status']} sans expérience liée")
        for m in r["markets"]:
            if m not in taxonomy["markets"] and m not in ("multi", "inconnu"):
                problems.append(f"{rid} : marché invalide {m}")
        for c in r.get("concepts", []):
            if c not in concept_ids:
                problems.append(f"{rid} : concept inconnu {c}")
        for e in r["experiments"]:
            if e not in exp_ids:
                problems.append(f"{rid} : expérience inconnue {e}")
        fiche = (root / r["fiche"]) if not r["fiche"].startswith("../") else (root / r["fiche"]).resolve()
        if not fiche.exists():
            problems.append(f"{rid} : fiche absente {r['fiche']}")
        elif DRAFT_MARK in fiche.read_text(encoding="utf-8"):
            problems.append(f"{rid} : fiche indexée encore marquée BROUILLON")
        src = r.get("source")
        if src:
            path = root / src["path"]
            if not path.exists():
                notes.append(f"{rid} : source non présente localement ({src['path']}, non publiée dans git) ; empreinte de référence {src['sha256'][:16]}")
            elif sha256_of(path) != src["sha256"]:
                problems.append(f"{rid} : SOURCE MODIFIÉE, empreinte différente de {src['sha256'][:16]}")
            elif path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
                problems.append(f"{rid} : source accessible en écriture, elle doit rester en lecture seule")
    index = root / "INDEX.md"
    if not index.exists() or index.read_text(encoding="utf-8") != render_text(root):
        problems.append("INDEX.md n'est pas à jour : lancer `render`")
    for n in notes:
        print(f"note : {n}")
    return problems


# ---------- ligne de commande ----------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=LIB, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--file", type=Path)
    a.add_argument("--url")
    a.add_argument("--title", required=True)
    a.add_argument("--type", default="transcription", choices=["transcription", "video", "repository", "article", "dossier", "robot", "tool"])
    a.add_argument("--author", default="inconnu")
    a.add_argument("--shared-by", default="inconnu")
    a.add_argument("--media", type=Path, action="append", default=[])
    d = sub.add_parser("dupes")
    d.add_argument("--file", type=Path)
    d.add_argument("--url")
    v = sub.add_parser("validate")
    v.add_argument("id")
    v.add_argument("--category", required=True)
    v.add_argument("--priority", required=True)
    v.add_argument("--utility", required=True)
    v.add_argument("--utility-reason", required=True)
    v.add_argument("--module", action="append")
    v.add_argument("--status", default="analysé")
    v.add_argument("--reason")
    v.add_argument("--market", action="append")
    v.add_argument("--topic")
    w = sub.add_parser("assess")
    w.add_argument("id")
    w.add_argument("--priority")
    w.add_argument("--utility")
    w.add_argument("--module", action="append")
    w.add_argument("--reason", required=True)
    s = sub.add_parser("status")
    s.add_argument("id")
    s.add_argument("new")
    s.add_argument("--experiment")
    k = sub.add_parser("link")
    k.add_argument("id")
    k.add_argument("experiment")
    q = sub.add_parser("search")
    for k in ("category", "market", "priority", "utility", "module", "status", "concept", "text"):
        q.add_argument(f"--{k}")
    sub.add_parser("verify")
    sub.add_parser("render")
    args = ap.parse_args(argv)
    root = args.root
    try:
        if args.cmd == "add":
            e = add(root, title=args.title, file=args.file, url=args.url, kind=args.type, author=args.author, shared_by=args.shared_by, media=args.media)
            p = e["proposal"]
            print(f"{e['id']} ajoutée à l'inbox : 00_INBOX/{e['id']}.md (brouillon)")
            print(f"  empreinte : {(e['source'] or {}).get('sha256', 'aucune (lien seulement, rien téléchargé)')}")
            print(f"  proposition : catégorie {p['category']}, priorité {p['priority']}, marchés {', '.join(e['markets'])}, concepts {', '.join(e['concepts']) or 'aucun'}")
            for r in p["reasons"]:
                print(f"  - {r}")
            print(f"  ressources proches : {', '.join(e['duplicates']['related']) or 'aucune'}")
            print(f"  ensuite : compléter la fiche, retirer la marque BROUILLON, puis `validate {e['id']} --category … --priority … --utility … --utility-reason …`")
        elif args.cmd == "dupes":
            text = read_text_source(args.file) if args.file else None
            digest = sha256_of(args.file) if args.file else None
            res = duplicates(root, text, digest, args.url, load(root, "taxonomy.json"))
            print(f"doublon exact : {', '.join(res['exact']) or 'aucun'}")
            print(f"concepts reconnus : {', '.join(res['concepts']) or 'aucun'}")
            print(f"ressources sur les mêmes concepts : {', '.join(res['related']) or 'aucune'}")
        elif args.cmd == "validate":
            e = validate(root, args.id, category=args.category, priority=args.priority, utility=args.utility, utility_reason=args.utility_reason,
                         modules=args.module, status=args.status, reason=args.reason, markets=args.market, topic=args.topic)
            print(f"{e['id']} indexée : {e['fiche']}, {e['priority']}, utilité {e['utility']}, {e['status']}")
        elif args.cmd == "assess":
            e = assess(root, args.id, reason=args.reason, priority=args.priority, utility=args.utility, modules=args.module)
            print(f"{e['id']} : priorité {e['priority']}, utilité {e['utility']} ({', '.join(e['utility_modules']) or 'aucun module'}) ; statut inchangé : {e['status']} ; évaluation précédente conservée")
        elif args.cmd == "status":
            e = set_status(root, args.id, args.new, args.experiment)
            print(f"{e['id']} : {e['status']}")
        elif args.cmd == "link":
            e = link(root, args.id, args.experiment)
            print(f"{e['id']} liée à {args.experiment} ; statut inchangé : {e['status']}")
        elif args.cmd == "search":
            res = search(root, **{k: getattr(args, k) for k in ("category", "market", "priority", "utility", "module", "status", "concept", "text")})
            for r in res:
                print(f"{r['id']}  {r['priority']}  {r.get('utility') or '—':<8} {r['status']:<12} {r['category']:<16} {', '.join(r['markets']):<18} {r['title']}")
            print(f"{len(res)} ressource(s)")
        elif args.cmd == "render":
            render(root)
            print("INDEX.md régénéré")
        elif args.cmd == "verify":
            problems = verify(root)
            for p in problems:
                print(f"PROBLÈME : {p}")
            print("bibliothèque cohérente" if not problems else f"{len(problems)} problème(s)")
            return 1 if problems else 0
    except LibraryError as exc:
        print(f"refusé : {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
