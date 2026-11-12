"""Bibliothèque de recherche en trading (trading-research-library/) : index, intégrité des sources, import, doublons, règles de statut.
Aucun test ne touche au robot ATO Gold Pilot, ne lance de testeur MT5 ni n'accède au réseau."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
LIB = REPO / "trading-research-library"
TOOL = LIB / "tools" / "library.py"
DEMO = LIB / "examples" / "demo_transcription.txt"
REELS = {"DfN5sGSobZT": ("RL-0001", "158d891d2ae9a3346e84c37c5a2d85f030106741146c88826e5ab7a5943187cf"),
         "DaN2apuMzTA": ("RL-0002", "be2c5c0fd3c27c95ec48dbc4219f3f2a36e3c900bf6f996cd632e0f9ad4c740a"),
         "DfVRPcox9Up": ("RL-0003", "8a907a2d26496f011b4644b34f46eb882c96ba201104e36ba6c223fb445359f5"),
         "DfNJwxWIWW8": ("RL-0004", "ccc4d03b80e64e0aedab90a7a41a58b913cadbd3372fbfcbdaa4568e18387f95"),
         "DfhxNJcsrEx": ("RL-0005", "e10f04a6ffb67116fd273a8b7a15e344fbf36dc9806a0d9bfc5e9a673912dba9")}
SECTIONS = ["Identification de la source", "Résumé fidèle", "Explication technique", "Conditions d'entrée et de sortie", "Marchés et temporalités",
            "Gestion du risque présentée", "Performances annoncées et résultats vérifiés", "Hypothèses implicites et informations manquantes",
            "Mise en œuvre possible dans AI Trader Optimizer", "Difficulté de développement", "Risques techniques et financiers",
            "Expériences nécessaires", "Priorité argumentée", "Liens"]


@pytest.fixture(scope="module")
def lib():
    spec = importlib.util.spec_from_file_location("research_library", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def copy(tmp_path):
    """A copy of the library laid out like the repository, so that links to docs/ and mt5/ resolve. The real catalog is never written."""
    root = tmp_path / "repo" / "trading-research-library"
    shutil.copytree(LIB, root, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("docs", "mt5"):
        (tmp_path / "repo" / name).symlink_to(REPO / name)
    yield root
    for p in root.rglob("*"):
        if p.is_file() and not p.is_symlink():
            os.chmod(p, stat.S_IRUSR | stat.S_IWUSR)


def catalog():
    return json.loads((LIB / "catalog.json").read_text(encoding="utf-8"))


def test_the_real_library_is_consistent(lib):
    assert lib.verify(LIB) == []


def test_the_index_is_generated_and_has_every_required_column(lib):
    text = (LIB / "INDEX.md").read_text(encoding="utf-8")
    assert text == lib.render_text(LIB)
    header = next(ln for ln in text.splitlines() if ln.startswith("| Id |"))
    for column in ("Id", "Titre", "Source", "Auteur", "Partagé par", "Ajout", "Catégorie", "Secondaires", "Marchés", "Stratégie ou technologie", "Priorité", "Utilité technique", "Statut", "Fiche"):
        assert f" {column} " in header, column
    for r in catalog()["resources"]:
        assert f"| {r['id']} |" in text


def test_the_five_videos_and_two_repositories_are_indexed_with_full_fiches():
    res = {r["id"]: r for r in catalog()["resources"]}
    for reel, (rid, digest) in REELS.items():
        r = res[rid]
        assert r["source_url"] == f"https://www.instagram.com/reel/{reel}/" and r["source"]["sha256"] == digest
        assert r["media"] and r["media"][0]["stored"] is False  # the video is fingerprinted, never copied
        fiche = (LIB / r["fiche"]).read_text(encoding="utf-8")
        for i, title in enumerate(SECTIONS, 1):
            assert f"## {i}. {title}" in fiche, (rid, title)
        assert "INCONNU" in fiche.upper() or "inconnu" in fiche
    repos = {r["source_url"]: r for r in res.values() if r["type"] == "repository"}
    assert {"https://github.com/Jakeschincariol/day-trader-skill", "https://github.com/Conway-Research/automaton",
            "https://github.com/tradesdontlie/tradingview-mcp"} <= set(repos)  # the library grows: later imports are allowed
    for r in repos.values():
        if not r["fiche"].startswith("../"):
            fiche = (LIB / r["fiche"]).read_text(encoding="utf-8")
            for i, title in enumerate(SECTIONS, 1):
                assert f"## {i}. {title}" in fiche, (r["id"], title)


def test_local_sources_are_immutable_copies_of_the_transcriptions():
    """Sources are not published in git; when present locally they must match their fingerprint and be read-only."""
    for r in catalog()["resources"]:
        src = r.get("source")
        if not src:
            continue
        path = LIB / src["path"]
        if not path.exists():
            continue
        assert hashlib.sha256(path.read_bytes()).hexdigest() == src["sha256"], r["id"]
        assert not path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), r["id"]
    gitignore = (REPO / ".gitignore").read_text(encoding="utf-8")
    assert "/trading-research-library/sources/*/" in gitignore  # third-party texts stay out of the public repository


def test_announced_performance_never_raises_a_priority(lib):
    taxonomy, cat = lib.load(LIB, "taxonomy.json"), catalog()
    rules = "Entry: sell when the candle closes below the level. Stop above the wick. Target the low."
    hype = " I have a ninety percent win rate and made 80,000 dollars, easy money, every single time."
    assert lib.propose(rules, taxonomy, cat)["priority"] == lib.propose(rules + hype, taxonomy, cat)["priority"]
    only_hype = lib.propose("This bot made 230,000 dollars in three months, 95% win rate." + " Comment AI for the DM.", taxonomy, cat)
    assert only_hype["priority"] == "P4" and only_hype["claims_unverified"]
    # and no indexed resource reached P1 on the strength of its claims
    for r in cat["resources"]:
        if r["claims_unverified"]:
            assert r["priority"] != "P1", r["id"]


def test_import_demo_end_to_end(lib, copy):
    expected = lib.next_id(copy, lib.load(copy, "catalog.json"))
    entry = lib.add(copy, file=DEMO, title="Démo", shared_by="test", today="2026-11-11")
    rid = entry["id"]
    assert rid == expected and entry["status"] == "nouveau"
    stored = copy / entry["source"]["path"]
    assert stored.read_bytes() == DEMO.read_bytes() and entry["source"]["sha256"] == hashlib.sha256(DEMO.read_bytes()).hexdigest()
    assert not stored.stat().st_mode & stat.S_IWUSR
    assert {"C-LIQUIDITY-SWEEP", "C-SESSION-EFFECTS"} <= set(entry["concepts"])
    assert {"RL-0001", "RL-0002"} <= set(entry["duplicates"]["related"])  # the same idea is linked, not duplicated
    assert any("EXP-0003" in r for r in entry["proposal"]["reasons"])     # and past negative results are pointed at
    assert entry["claims_unverified"] and entry["proposal"]["priority"] != "P1"
    with pytest.raises(lib.LibraryError, match="brouillon"):
        lib.validate(copy, rid, category="strategies", priority="P2", utility="faible", utility_reason="démo")
    draft = copy / "00_INBOX" / f"{rid}.md"
    draft.write_text(draft.read_text(encoding="utf-8").replace(lib.DRAFT_MARK, ""), encoding="utf-8")
    lib.validate(copy, rid, category="strategies", priority="P3", markets=["metaux"], utility="faible", utility_reason="démo : rien à intégrer")
    assert [r["id"] for r in lib.search(copy, market="metaux", concept="C-LIQUIDITY-SWEEP")] == ["RL-0002", rid]
    assert {r["id"] for r in lib.search(copy, priority="P3", status="analysé", category="strategies")} == {rid}
    assert f"| {rid} |" in (copy / "INDEX.md").read_text(encoding="utf-8")
    assert lib.verify(copy) == []
    os.chmod(stored, stat.S_IRUSR | stat.S_IWUSR)
    stored.write_text("altéré", encoding="utf-8")
    os.chmod(stored, stat.S_IRUSR)
    assert any("SOURCE MODIFIÉE" in p for p in lib.verify(copy))


def test_exact_duplicates_are_refused_and_links_are_never_downloaded(lib, copy):
    with pytest.raises(lib.LibraryError, match="doublon exact de RL-0002"):
        lib.add(copy, file=_reel_or_copy(copy, "RL-0002"), title="encore")
    with pytest.raises(lib.LibraryError, match="doublon exact de RL-0006"):
        lib.add(copy, url="https://github.com/Jakeschincariol/day-trader-skill", title="encore", kind="repository")
    entry = lib.add(copy, url="https://example.org/article", title="lien seul", kind="article")
    assert entry["source"] is None


def _reel_or_copy(copy: Path, rid: str) -> Path:
    """The real transcription when this clone has it; otherwise a file with the same fingerprint cannot exist, so the stored copy is used."""
    path = copy / "sources" / rid / "source.txt"
    if not path.exists():
        pytest.skip("transcriptions non présentes sur ce clone (non publiées dans git)")
    return path


def test_executables_and_binaries_are_refused(lib, copy, tmp_path):
    for name, data in (("run.py", b"print(1)"), ("x.sh", b"rm -rf /"), ("bot.ex5", b"MZ"), ("page.html", b"<script>"), ("t.txt", b"a\x00b")):
        f = tmp_path / name
        f.write_bytes(data)
        with pytest.raises(lib.LibraryError):
            lib.add(copy, file=f, title=name)
    assert not list((copy / "00_INBOX").glob("RL-*.json"))
    src = TOOL.read_text(encoding="utf-8")
    for forbidden in ("subprocess", "urllib", "requests", "os.system", "exec(", "eval(", "socket", "mt5/experts"):
        assert forbidden not in src, forbidden


def test_status_moves_one_step_at_a_time_and_verdicts_need_a_tested_experiment(lib, copy):
    assert {r["id"]: r["status"] for r in catalog()["resources"]}["RL-0002"] == "formalisé"  # formalised in EXP-0008, 2026-11-11
    with pytest.raises(lib.LibraryError, match="une étape à la fois"):
        lib.set_status(copy, "RL-0002", "testé")
    with pytest.raises(lib.LibraryError, match="une étape à la fois"):
        lib.set_status(copy, "RL-0003", "prêt_à_tester", experiment="EXP-0008")
    lib.set_status(copy, "RL-0004", "formalisé")  # a resource no experiment is linked to
    with pytest.raises(lib.LibraryError, match="exige une expérience"):
        lib.set_status(copy, "RL-0004", "prêt_à_tester")
    lib.set_status(copy, "RL-0002", "prêt_à_tester", experiment="EXP-0008")
    lib.set_status(copy, "RL-0002", "testé")
    with pytest.raises(lib.LibraryError, match="rien n'est validé sans test"):
        lib.set_status(copy, "RL-0002", "retenu")  # EXP-0008 is only proposed: no result, no verdict
    with pytest.raises(lib.LibraryError, match="jamais réécrit"):
        lib.set_status(copy, "RL-0010", "analysé")  # the commercial robots stay rejected


def test_past_negative_results_are_kept_word_for_word():
    exps = {x["id"]: x for x in catalog()["experiments"]}
    assert all(exps[f"EXP-000{i}"]["status"] == "rejeté" for i in range(1, 8))
    assert "t = −0,36" in exps["EXP-0001"]["result"] and "−593,36 $" in exps["EXP-0001"]["result"]
    assert "−913,43 $" in exps["EXP-0002"]["result"] and "t = 0,18" in exps["EXP-0003"]["result"]
    assert "t = −0,12" in exps["EXP-0004"]["result"] and "4,23 % contre 4,40 %" in exps["EXP-0005"]["result"]
    assert "DD 95,75 %" in exps["EXP-0006"]["result"] and "−805,16 $" in exps["EXP-0007"]["result"]
    assert exps["EXP-0008"]["status"] == "proposé" and exps["EXP-0008"]["result"] is None
    for x in exps.values():
        assert (LIB / x["fiche"]).exists()


def test_priority_and_technical_utility_are_two_separate_assessments(lib, copy):
    taxonomy, res = lib.load(LIB, "taxonomy.json"), catalog()["resources"]
    for r in res:
        assert r["utility"] in taxonomy["utility_levels"] and r["utility_reason"].strip(), r["id"]
        assert set(r["utility_modules"]) <= set(taxonomy["modules"]), r["id"]
    pairs = {(r["priority"], r["utility"]) for r in res}
    assert ("P3", "élevée") in pairs and ("P4", "faible") in pairs  # the two scales really are independent
    # utility is a human judgement: never proposed, so announced gains cannot reach it either
    assert "utility" not in lib.propose("95% win rate, 80,000 dollars, easy money", taxonomy, catalog())
    entry = lib.add(copy, file=DEMO, title="Démo", today="2026-11-11")
    draft = copy / "00_INBOX" / f"{entry['id']}.md"
    assert "Utilité technique : non évaluée" in draft.read_text(encoding="utf-8")
    draft.write_text(draft.read_text(encoding="utf-8").replace(lib.DRAFT_MARK, ""), encoding="utf-8")
    with pytest.raises(lib.LibraryError, match="raison"):
        lib.validate(copy, entry["id"], category="strategies", priority="P3", utility="moyenne", utility_reason=" ")
    with pytest.raises(lib.LibraryError, match="utilité inconnue"):
        lib.validate(copy, entry["id"], category="strategies", priority="P3", utility="haute", utility_reason="x")
    with pytest.raises(lib.LibraryError, match="module inconnu"):
        lib.validate(copy, entry["id"], category="strategies", priority="P3", utility="moyenne", utility_reason="x", modules=["mt5_demo"])
    # a re-assessment keeps the previous one and never moves the status
    before = next(r for r in lib.load(copy, "catalog.json")["resources"] if r["id"] == "RL-0006")
    after = lib.assess(copy, "RL-0006", utility="faible", reason="test de réévaluation", today="2026-11-12")
    assert after["utility"] == "faible" and after["priority"] == before["priority"] and after["status"] == before["status"]
    assert after["assessment_history"][-1]["utility"] == before["utility"] == "moyenne"
    with pytest.raises(lib.LibraryError, match="raison"):
        lib.assess(copy, "RL-0006", priority="P1", reason="")
    assert [r["id"] for r in lib.search(copy, utility="faible", module="risk_guardian")] == ["RL-0006"]
    assert lib.verify(copy) == []


def test_exp_0008_is_formalised_only_through_its_comparison_with_the_rejected_asian_experiments():
    exp = next(x for x in catalog()["experiments"] if x["id"] == "EXP-0008")
    assert "EXP-0001" in exp["comparison"] and "EXP-0003" in exp["comparison"]
    assert exp["status"] == "proposé" and exp["result"] is None and exp["code_version"].startswith("aucun")  # written, not frozen, not run
    fiche = (LIB / exp["fiche"]).read_text(encoding="utf-8")
    comparison, protocol = fiche.split("## 2. Règles", 1)
    assert "EXP-0001 (v0.2 S1)" in comparison and "EXP-0003 (v0.2 S3)" in comparison and "**Conclusion.**" in comparison
    for gate in ("G1", "G2", "G3"):
        assert gate in protocol
    assert "t ≥ 2,4" in protocol and "n'est pas autorisé aujourd'hui" in protocol


def test_the_library_never_touches_the_demo_robot():
    for path in LIB.rglob("*"):
        if path.is_file() and path.suffix in (".py", ".json"):
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"ATO_Gold_Pilot(_Demo)?\.(mq5|ex5)|AUTHORISED_BINARY|preflight_demo", text), path


def test_a_fresh_clone_without_the_local_sources_is_still_consistent(lib, copy):
    """Transcriptions are not published: verify reports them as absent locally, it does not fail."""
    for p in (copy / "sources").glob("RL-*"):
        for f in p.iterdir():
            os.chmod(f, stat.S_IRUSR | stat.S_IWUSR)
        shutil.rmtree(p)
    assert lib.verify(copy) == []
