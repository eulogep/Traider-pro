"""Strategy intake: from a resource (PDF, transcript, rules document, configuration, trade history, hypothesis) to a
specification draft, a list of ambiguities, an implementation skeleton and a pre-registration draft.

    report = intake("Strategie_X.pdf", title="Stratégie X", kind="pdf")
    report.write(Path("docs/strategies/strategie-x"))      # spec, questions, stub, protocol draft, report.json

What it does, deterministically and without any language model:
  1. reads the resource (PDF text via macOS PDFKit when available; text, Markdown, JSON, YAML-like key: value,
     CSV/XLSX trade histories through `armand.thybor_import`) and fingerprints it (SHA-256);
  2. lists the candidate RULES (sentences with a number, a comparison or a condition) and the PARAMETERS
     (number + unit + context);
  3. detects AMBIGUITIES: identifiers used but never defined, vague qualifiers with no threshold, missing elements of a
     complete specification (universe, timeframe, entry, stop, exit, size, costs, time zone, venue), risk flags (high
     leverage, winners-only reporting, automatic transfers, an autonomous agent deciding at run time);
  4. writes a specification draft, the questions to ask the author, a code skeleton for the Frontier intent interface
     (`frontier.strategies`: a function returning intents), and a pre-registration draft with status `proposé`.

What it never does: it does not decide a rule, does not run a backtest, does not register a result. FINANCIAL
VALIDATION IS A SEPARATE STEP: a protocol committed before any run, data never consulted, realistic costs
(see trading-research-library/README.md). The technical development produced here proves nothing about profitability.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

KINDS = ("pdf", "transcript", "rules", "config", "history", "hypothesis")

SPEC_ELEMENTS: dict[str, tuple[str, ...]] = {
    "univers d'instruments": ("instrument", "symbole", "actif", "paire", "btc", "eth", "xau", "or ", "eurusd", "crypto", "forex", "indice", "symbol", "asset"),
    "unité de temps et cadence": ("minute", "heure", "h1", "h4", "m15", "m5", "m1", "daily", "journalier", "timeframe", "bougie", "candle", "cadence"),
    "règle d'entrée": ("entrée", "entree", "entrer", "achat", "acheter", "vente", "vendre", "long", "short", "buy", "sell", "entry"),
    "stop de protection": ("stop", "sl ", "stop-loss", "stoploss", "invalidation"),
    "règle de sortie ou objectif": ("tp", "take", "objectif", "cible", "sortie", "clôture", "cloture", "exit", "target"),
    "taille de position": ("lot", "taille", "quantité", "quantite", "risque", "marge", "levier", "size", "risk", "%"),
    "coûts (frais, spread, glissement)": ("frais", "commission", "spread", "slippage", "glissement", "fee", "swap", "funding"),
    "fuseau horaire": ("utc", "gmt", "heure de paris", "new york", "londres", "serveur", "timezone", "fuseau"),
    "lieu d'exécution (courtier, bourse)": ("courtier", "broker", "binance", "vantage", "mt5", "mt4", "bourse", "exchange", "connecteur", "plateforme"),
}
VAGUE_TERMS = ("trop loin", "dégradé", "degrade", "cassée", "cassee", "structure", "environ", "à peu près", "fort ", "forte ", "faible",
               "important", "significatif", "rapide", "proche", "qualité", "qualite", "selon le contexte", "si nécessaire", "si besoin",
               "à discrétion", "discretion", "décisive", "decisive", "too far", "strong", "approximately", "roughly", "about ", "clean ",
               "propre", "bon moment", "confirmation", "momentum", "tendance claire", "zone")
RISK_FLAGS: tuple[tuple[str, str], ...] = (
    (r"(?:levier|leverage)\s*(?:de\s*)?[×x]?\s*([1-9]\d+)|[×x]\s*([1-9]\d+)", "levier élevé : un stop serré devient proche du prix de liquidation, et une suite de pertes vide le compte vite"),
    (r"notification[^.]{0,80}(?:gagn|gain|positi)", "seuls les gains seraient signalés : biais de sélection dans tout résultat rapporté"),
    (r"transf[ée]rer|transfer", "transferts automatiques entre portefeuilles : hors du périmètre d'une stratégie, à ne jamais automatiser"),
    (r"agent|autonome|sans poser de question|llm|intelligence artificielle", "décision confiée à un agent : à remplacer par des règles déterministes et vérifiables"),
    (r"martingale|grille|grid|moyenne à la baisse|averag", "renforcement des positions perdantes : perte non bornée"),
    (r"garanti|sans risque|cash machine|100 ?%|x\d{2,}", "promesse de gain : aucune valeur de preuve"),
)
RULE_CUES = re.compile(r"(\d|%|[<>≤≥=×]|\bsi\b|\bdès\b|\bquand\b|\blorsque\b|\bsinon\b|\bif\b|\bwhen\b|\babove\b|\bbelow\b|au-dessus|en dessous|supérieur|inférieur)", re.I)
PARAM = re.compile(r"(?P<sign>[−\-+])?\s?(?P<num>\d+(?:[.,]\d+)?)\s?(?P<unit>%|bps|pips?|points?|minutes?|min\b|heures?|h\b|jours?|bougies?|clôtures?|ticks?|lots?|×|x\b|€|\$|usd|usdt)?", re.I)
IDENT = re.compile(r"\b([a-z]{2,}_[a-z0-9_]{2,})\b")


class IntakeError(ValueError):
    pass


@dataclass
class Ambiguity:
    id: str
    kind: str
    text: str
    question: str


@dataclass
class IntakeReport:
    title: str
    kind: str
    source_name: str
    sha256: str
    bytes: int
    text: str
    rules: list[dict] = field(default_factory=list)
    parameters: list[dict] = field(default_factory=list)
    ambiguities: list[Ambiguity] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)
    history_summary: dict | None = None
    financial_validation: str = "NON COMMENCÉE : exige un protocole pré-enregistré, des données jamais consultées et des coûts réalistes"

    # ---------------- outputs ----------------
    def slug(self) -> str:
        return re.sub(r"[^a-z0-9]+", "-", self.title.lower()).strip("-")[:60] or "strategie"

    def spec_markdown(self) -> str:
        lines = [f"# {self.title} — spécification (brouillon généré, à compléter)", "",
                 f"**Source :** `{self.source_name}` ({self.kind}, {self.bytes} octets, SHA-256 `{self.sha256}`).",
                 "**Statut : brouillon technique.** Aucune règle n'est tranchée par l'outil. Chaque ambiguïté ci-dessous doit recevoir une "
                 "réponse de l'auteur ou une hypothèse datée et justifiée avant tout codage définitif.",
                 f"**Validation financière : {self.financial_validation}.**", "",
                 "## 1. Règles candidates (phrases du document qui contiennent une condition, un nombre ou une comparaison)", "",
                 "| # | Catégorie supposée | Texte |", "|---|---|---|"]
        lines += [f"| R{i + 1} | {r['category']} | {r['text'].replace('|', '/')} |" for i, r in enumerate(self.rules)]
        lines += ["", "## 2. Paramètres repérés", "", "| Valeur | Unité | Contexte |", "|---|---|---|"]
        lines += [f"| {p['value']} | {p['unit'] or '—'} | {p['context'].replace('|', '/')} |" for p in self.parameters[:80]]
        lines += ["", "## 3. Ambiguïtés détectées", "", "| ID | Type | Élément | Question à poser |", "|---|---|---|---|"]
        lines += [f"| {a.id} | {a.kind} | {a.text.replace('|', '/')} | {a.question.replace('|', '/')} |" for a in self.ambiguities]
        lines += ["", "## 4. Signaux d'alerte", ""] + [f"- {f}" for f in self.risk_flags] + (["- aucun"] if not self.risk_flags else [])
        if self.history_summary:
            lines += ["", "## 5. Historique de transactions fourni", "", "```json", json.dumps(self.history_summary, indent=1, ensure_ascii=False, default=str), "```"]
        lines += ["", "## 6. Étapes suivantes", "",
                  "1. Obtenir les réponses aux questions (fichier `QUESTIONS.md`), ou consigner une hypothèse datée par ambiguïté.",
                  "2. Coder les règles dans `strategy_stub.py`, une fonction déterministe qui renvoie des intentions, sans regard vers le futur ; tests de causalité.",
                  "3. Rédiger et commiter le protocole (`PREREGISTRATION_DRAFT.md`) **avant** tout passage sur des données.",
                  "4. Mesurer avec le simulateur existant (Frontier pour l'intrajournalier, Armand pour les futures à marge isolée), aux coûts nominal, stressé et sévère, avec un placebo.",
                  "5. Publier les signaux, si demandé, par `platform.signals` (canal simulé), jamais vers un compte."]
        return "\n".join(lines) + "\n"

    def questions_markdown(self) -> str:
        out = [f"# {self.title} — questions à l'auteur", "", "Merci de répondre point par point. **N'envoyez ni identifiant, ni mot de passe, ni clé d'API.**", ""]
        out += [f"{i + 1}. **[{a.id}]** {a.question}" for i, a in enumerate(self.ambiguities)]
        return "\n".join(out) + "\n"

    def stub_python(self) -> str:
        params = {f"p{i + 1}": p["value"] for i, p in enumerate(self.parameters[:20])}
        rules = "\n".join(f"#   R{i + 1} [{r['category']}] {r['text'][:150]}" for i, r in enumerate(self.rules[:40]))
        amb = ", ".join(a.id for a in self.ambiguities) or "aucune"
        return f'''"""{self.title} — implémentation déterministe : SQUELETTE généré par ato_intake, à compléter.

Interface : celle des familles du laboratoire Frontier (`frontier.strategies`). Une fonction reçoit le contexte des
barres et renvoie des intentions (t_decision, side, stop, target, t_expiry), que le simulateur existant exécute avec
ses coûts. Aucune décision ne doit utiliser une donnée postérieure à t_decision.

Source : {self.source_name} (SHA-256 {self.sha256[:16]}…). Ambiguïtés non tranchées : {amb}.
"""

from __future__ import annotations

import pandas as pd

# paramètres repérés dans la source (à renommer et à justifier un par un)
PARAMS = {json.dumps(params, ensure_ascii=False)}

# règles candidates de la source :
{rules}


def generate_intents(ctx, **params) -> pd.DataFrame:
    """Renvoie un DataFrame aux colonnes de `frontier.sim.INTENT_COLUMNS`."""
    raise NotImplementedError("règles à coder depuis la spécification ; ambiguïtés {amb} à trancher d'abord")
'''

    def prereg_markdown(self) -> str:
        return f"""# EXP-XXXX — {self.title} (brouillon de pré-enregistrement, statut : proposé)

**À compléter et à commiter AVANT tout passage sur des données.** Rien de ce brouillon n'a été mesuré.

| Champ | Valeur |
|---|---|
| Source | `{self.source_name}`, SHA-256 `{self.sha256}` |
| Règles | spécification `SPECIFICATION.md`, ambiguïtés tranchées : … |
| Données | jeu, période de développement, période scellée (jamais consultée) : … |
| Coûts | nominal / stressé / sévère : … |
| Variantes | liste fermée, une modification par variante : … |
| Contrôles | placebo (sens au hasard aux mêmes moments), stratégie inverse, référence passive : … |
| Mesures | net après coûts, avant coûts, réussite, profit factor, drawdown, horizons, par instrument : … |
| Règles de décision | fixées maintenant, avant les résultats (t ≥ 2,5, coût sévère, voisinage des réglages, stabilité dans le temps…) : … |
| Comparaisons multiples | nombre d'essais déclaré : … |

**Séparation des rôles.** L'implémentation technique peut être terminée et testée sans qu'aucune validation financière n'existe. Le verdict financier ne vient que de ce protocole.
"""

    def to_json(self) -> dict:
        d = asdict(self)
        d.pop("text")
        return d

    def write(self, out_dir: Path) -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        files = {"SPECIFICATION.md": self.spec_markdown(), "QUESTIONS.md": self.questions_markdown(),
                 "strategy_stub.py": self.stub_python(), "PREREGISTRATION_DRAFT.md": self.prereg_markdown(),
                 "intake_report.json": json.dumps(self.to_json(), indent=1, ensure_ascii=False, default=str)}
        written = []
        for name, body in files.items():
            p = out_dir / name
            p.write_text(body, encoding="utf-8")
            written.append(p)
        return written


# ---------------- reading ----------------
def pdf_text(path: Path) -> str:
    """Text of a PDF with macOS PDFKit (no third-party package). Raises IntakeError elsewhere: give a text export."""
    swift = shutil.which("swift")
    if swift is None:
        raise IntakeError("lecture PDF indisponible sur cette machine : fournir un export texte du document")
    code = ('import PDFKit\nlet d = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!\n'
            'for i in 0..<d.pageCount { print(d.page(at: i)?.string ?? "") }\n')
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "pdftext.swift"
        script.write_text(code, encoding="utf-8")
        res = subprocess.run([swift, str(script), str(path)], capture_output=True, text=True, timeout=300)
    if res.returncode != 0 or not res.stdout.strip():
        raise IntakeError("PDF illisible (scanné ?) : fournir un export texte")
    return res.stdout


def read_resource(path: Path, kind: str) -> tuple[str, dict | None]:
    if kind == "pdf":
        return pdf_text(path), None
    if kind == "history":
        from ..armand.thybor_import import load_history, summarise
        hist = load_history(path)
        return "", {"resume": summarise(hist.trades), "colonnes_reconnues": hist.mapping, "colonnes_ignorees": hist.ignored_columns,
                    "lignes_rejetees": len(hist.rejected_rows), "avertissements": hist.warnings}
    raw = path.read_text(encoding="utf-8", errors="replace")
    if kind == "config" and path.suffix.lower() == ".json":
        flat = []

        def walk(prefix: str, x) -> None:
            if isinstance(x, dict):
                for k, v in x.items():
                    walk(f"{prefix}.{k}" if prefix else str(k), v)
            else:
                flat.append(f"{prefix} = {x}")
        walk("", json.loads(raw))
        return "\n".join(flat), None
    return raw, None


# ---------------- analysis ----------------
def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.;:!?])\s+|\n+|•", text)
    return [re.sub(r"\s+", " ", p).strip(" -—•\t") for p in parts if len(p.strip()) > 3]


def _category(s: str) -> str:
    low = s.lower()
    for cat, keys in (("sortie / objectif", ("tp", "take", "objectif", "clôtur", "sortie", "break-even", "break even")),
                      ("stop / risque", ("sl ", "stop", "perte", "drawdown", "risque")),
                      ("taille / marge", ("marge", "levier", "lot", "quantité", "taille", "capital")),
                      ("entrée", ("entrée", "entree", "ordre", "achat", "long", "short", "poi", "limite", "marché")),
                      ("filtre / biais", ("biais", "filtre", "fenêtre", "range", "tendance", "momentum", "volatil")),
                      ("cadence / temps", ("minute", "heure", "run", "contrôle", "session", "jour"))):
        if any(k in low for k in keys):
            return cat
    return "autre"


def analyse(text: str) -> tuple[list[dict], list[dict], list[Ambiguity], list[str]]:
    sents = _sentences(text)
    rules = [{"text": s[:300], "category": _category(s)} for s in sents if RULE_CUES.search(s)]
    params = []
    for s in sents:
        for m in PARAM.finditer(s):
            num = m.group("num")
            if len(num) > 7:
                continue
            params.append({"value": (m.group("sign") or "").replace("−", "-") + num.replace(",", "."), "unit": (m.group("unit") or "").lower(), "context": s[:160]})
    low = text.lower()
    amb: list[Ambiguity] = []

    def add(kind: str, txt: str, q: str) -> None:
        amb.append(Ambiguity(f"A{len(amb) + 1}", kind, txt, q))

    used = sorted(set(IDENT.findall(text)))
    # names of connector or API functions (get_…, open_…) are actions, not quantities to define
    used = [u for u in used if not re.match(r"(get|list|set|open|close|cancel|create|update|place|fetch|send|post)_", u)]
    for ident in used:
        defined = re.search(rf"\b{re.escape(ident)}\b\s*(=|:|est\b|désigne|correspond|signifie|is\b|means)", text)
        if not defined:
            add("identifiant non défini", ident, f"Que désigne exactement « {ident} » (calcul, fenêtre, bougies prises en compte) ?")
    for term in VAGUE_TERMS:
        for s in sents:
            if term in s.lower() and not re.search(r"\d", s):
                add("qualificatif sans seuil", f"« {term.strip()} » : {s[:140]}", f"Quel seuil chiffré définit « {term.strip()} » dans : « {s[:120]} » ?")
                break
    for element, keys in SPEC_ELEMENTS.items():
        if not any(k in low for k in keys):
            add("élément absent", element, f"Le document ne précise pas : {element}. Que faut-il utiliser ?")
    if re.search(r"ratio\s+(?:risque|rendement|r\s?:\s?r|reward)", low) and re.search(r"(?:sl|tp|stop|objectif)[^.]{0,60}\d+\s?%", low):
        add("contradiction possible", "ratio rendement/risque avec stop et objectifs fixes",
            "Comment le ratio rendement/risque peut-il varier si le stop et les objectifs sont fixés en pourcentage ?")
    flags = []
    for pattern, message in RISK_FLAGS:
        if re.search(pattern, low):
            flags.append(message)
    return rules, params, amb, flags


def intake(path: str | Path, *, title: str, kind: str) -> IntakeReport:
    p = Path(path)
    if kind not in KINDS:
        raise IntakeError(f"type inconnu : {kind} (attendus : {', '.join(KINDS)})")
    if not p.is_file():
        raise IntakeError(f"fichier introuvable : {p}")
    raw = p.read_bytes()
    text, hist = read_resource(p, kind)
    rules, params, amb, flags = analyse(text) if text else ([], [], [], [])
    return IntakeReport(title=title, kind=kind, source_name=p.name, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), text=text,
                        rules=rules, parameters=params, ambiguities=amb, risk_flags=flags, history_summary=hist)


def library_add_command(report: IntakeReport, text_copy: Path, original: Path, shared_by: str = "inconnu") -> list[str]:
    """The library command that registers the resource (fingerprint, read-only copy, 14-section fiche draft)."""
    kind = {"pdf": "article", "transcript": "transcription", "rules": "article", "config": "tool", "history": "dossier", "hypothesis": "article"}[report.kind]
    cmd = ["python3", "trading-research-library/tools/library.py", "add", "--file", str(text_copy), "--title", report.title,
           "--type", kind, "--shared-by", shared_by]
    if original != text_copy:
        cmd += ["--media", str(original)]
    return cmd
