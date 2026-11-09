"""Adversarial tests of evidence gates, immutability and multi-instrument boundaries."""

import hashlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor

import pytest

from ai_trader_optimizer.api import create_app
from ai_trader_optimizer.data import synthetic_dataset
from ai_trader_optimizer.qualification import QualificationError, build_program, load_review, publish_review
from ai_trader_optimizer.qualification.program import ROOT, Source
from ai_trader_optimizer.services import default_config, run_and_store
from ai_trader_optimizer.storage import CorruptRunError, LabCatalog
from ai_trader_optimizer.storage.integrity import canonical_json
from ai_trader_optimizer.strategies import load_catalog

from conftest import LocalClient

BASELINE = "baseline.ema_trend_3bars@1.0.0"


@pytest.fixture
def case(lab_dir):
    cat = LabCatalog()
    ds = synthetic_dataset(42, 2)
    cat.save_dataset(ds)
    spec = load_catalog().specs[BASELINE]
    result = run_and_store(cat, ds, spec, default_config())
    return cat, result.manifest["run_id"]


def test_program_records_failures_and_does_not_promote_missing_markets():
    program = build_program()
    by_id = {c["id"]: c for c in program["candidates"]}
    assert by_id["v03.h1"]["status"] == by_id["v03.h3"]["status"] == "rejected"
    assert by_id["exp.0008"]["status"] == "proposed"
    assert len(by_id["exp.0008"]["open_questions"]) == 4
    assert by_id["fx.usdjpy"]["status"] == "unresearched"
    assert all(not c["live_eligible"] for c in by_id.values())
    assert all(c["source_integrity"] for c in by_id.values() if c["sources"])


@pytest.mark.parametrize("path", [".env", "../secret.md", "/tmp/s.md", "mt5/../secret.md", "mt5/a.dat", "mt5/config/a.md"])
def test_source_whitelist_refuses_secrets_and_traversal(path):
    with pytest.raises(ValueError):
        Source(path=path, sha256="0" * 64, role="protocol")


def test_altered_or_missing_document_refuses_conclusion(tmp_path):
    shutil.copytree(ROOT / "quant/program", tmp_path / "quant/program")
    # No evidence files copied: a declared rejection cannot be treated as verified.
    by_id = {c["id"]: c for c in build_program(tmp_path)["candidates"]}
    assert by_id["v03.h1"]["status"] == "evidence_refused"
    source = by_id["v03.h1"]["sources"][0]["path"]
    p = tmp_path / source
    p.parent.mkdir(parents=True)
    p.write_text("fake successful conclusion")
    source_status = build_program(tmp_path)["candidates"][2]["sources"][0]["status"]
    assert source_status == "changed"


def test_synthetic_profitable_or_losing_run_never_qualifies_for_selection(case):
    cat, run_id = case
    receipt = publish_review(cat, "baseline.ema3", run_id)
    r = receipt["review"]
    assert r["technical_status"] == "verified"
    assert r["selection_status"] == "not_validated" and r["live_eligible"] is False
    gates = {g["code"]: g["status"] for g in r["gates"]}
    assert gates["historical"] == "blocked" and gates["statistics"] == "not_validated"
    assert len(r["dataset_sha256"]) == 64
    assert load_review(cat, receipt["review_id"]) == receipt


def test_cannot_attach_xauusd_result_to_eurusd_candidate(case):
    cat, run_id = case
    r = publish_review(cat, "fx.eurusd", run_id)["review"]
    assert r["technical_status"] == "blocked"
    assert next(g for g in r["gates"] if g["code"] == "identity")["status"] == "blocked"


def test_review_is_create_only_idempotent_and_safe_under_concurrent_writers(case):
    cat, run_id = case
    receipt = publish_review(cat, "baseline.ema3", run_id)
    path = cat.root / "qualifications" / f"{receipt['review_id']}.json"
    before = path.stat().st_mtime_ns
    with ThreadPoolExecutor(max_workers=2) as pool:
        copies = list(pool.map(lambda _: publish_review(cat, "baseline.ema3", run_id), range(2)))
    assert copies == [receipt, receipt]
    assert path.stat().st_mtime_ns == before
    assert not path.stat().st_mode & 0o222
    assert not list(path.parent.glob(".staging-*"))


def test_tamper_and_rehashed_forgery_are_both_rejected(case):
    cat, run_id = case
    receipt = publish_review(cat, "baseline.ema3", run_id)
    path = cat.root / "qualifications" / f"{receipt['review_id']}.json"
    path.chmod(0o644)
    receipt["review"]["live_eligible"] = True
    path.write_bytes(canonical_json(receipt))
    with pytest.raises(QualificationError):
        load_review(cat, path.stem)
    forged_id = hashlib.sha256(canonical_json(receipt["review"])).hexdigest()
    receipt["review_id"] = forged_id
    forged_path = path.with_name(f"{forged_id}.json")
    forged_path.write_bytes(canonical_json(receipt))
    with pytest.raises(QualificationError):
        load_review(cat, forged_id)


def test_corrupted_financial_artifact_cannot_be_reviewed(case):
    cat, run_id = case
    path = cat.run_dir(run_id) / "metrics.json"
    path.chmod(0o644)
    metrics = json.loads(path.read_bytes())
    metrics["net_pnl"] = 999999
    path.write_text(json.dumps(metrics))
    with pytest.raises(CorruptRunError):
        publish_review(cat, "baseline.ema3", run_id)
    assert not (cat.root / "qualifications").exists()


def test_full_api_validates_inputs_guards_mutations_and_reloads_review(case):
    cat, run_id = case
    client = LocalClient(create_app(cat))
    assert client.get("/api/v1/research/program").status_code == 200
    body = {"candidate_id": "baseline.ema3", "run_id": run_id}
    foreign = client.post("/api/v1/research/reviews", json=body, headers={"Origin": "https://evil.example"})
    assert foreign.status_code == 403 and not (cat.root / "qualifications").exists()
    assert client.post("/api/v1/research/reviews", json={**body, "run_id": "../x"}).status_code == 422
    assert client.post("/api/v1/research/reviews", json={**body, "live_eligible": True}).status_code == 422
    response = client.post("/api/v1/research/reviews", json=body)
    assert response.status_code == 201, response.text
    receipt = response.json()
    assert client.get(f"/api/v1/research/reviews/{receipt['review_id']}").json() == receipt
    assert client.get("/api/v1/health").json()["order_routes"] == 0
