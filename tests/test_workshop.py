"""Offline unit & lab integration tests."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from qdrant_client import QdrantClient, models

import qdrant_workshop.cli as cli_mod

from qdrant_workshop import (
    compute_qpp_signals,
    ndcg,
    oracle_ceiling,
    paired_interval,
    preflight_hybrid_search,
    validate_queries,
)
from qdrant_workshop.cli import main as cli_main
from qdrant_workshop.fixtures import DENSE_DIM, resolve_qdrant_url, seed_collections
from labs.workshop_lab import agentic_retrieve, hybrid_query, step_eval, step_preflight, step_query, step_seed


@pytest.fixture()
def client():
    c = QdrantClient(":memory:")
    yield c
    c.close()


def codes(findings):
    return {f.code for f in findings}


def test_preflight_catches_missing_idf_and_nested_fusion(client):
    seed_collections(client, remote=False)
    broken = preflight_hybrid_search(client, "agent_demo_broken", "bm25")
    assert "idf_missing" in codes(broken)

    fusion = models.FusionQuery(fusion=models.Fusion.DBSF)
    inner = models.Prefetch(query=fusion, score_threshold=0.5)
    req = models.QueryRequest(query=fusion, prefetch=inner)
    res = preflight_hybrid_search(client, "agent_demo", "bm25", query_request=req)
    assert {"nested_fusion", "fusion_threshold", "quantization_checked"} <= codes(res)

    undersized_req = models.QueryRequest(
        prefetch=[
            models.Prefetch(
                query=[0.1] * DENSE_DIM,
                using="dense",
                filter=models.Filter(must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]),
                limit=5,
            ),
            models.Prefetch(
                query=models.SparseVector(indices=[0], values=[1.0]),
                using="bm25",
                filter=models.Filter(must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]),
                limit=5,
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=5,
    )
    res_under = preflight_hybrid_search(client, "agent_demo", "bm25", query_request=undersized_req)
    assert {"undersized_prefetch_limit", "unscoped_tenant_idf"} <= codes(res_under)


def test_preflight_unindexed_filter_remote_vs_local(client):
    req = models.QueryRequest(
        prefetch=[
            models.Prefetch(
                query=[0.1] * DENSE_DIM,
                using="dense",
                filter=models.Filter(
                    must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]
                ),
                limit=5,
            )
        ],
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=5,
    )
    seed_collections(client, remote=False)
    assert "filter_index_unverified" in codes(preflight_hybrid_search(client, "agent_demo", "bm25", query_request=req))

    fake_info = SimpleNamespace(
        status=models.CollectionStatus.GREEN,
        config=SimpleNamespace(
            params=SimpleNamespace(
                vectors={"dense": models.VectorParams(size=DENSE_DIM, distance=models.Distance.COSINE)},
                sparse_vectors={"bm25": models.SparseVectorParams(modifier=models.Modifier.IDF)},
            )
        ),
        payload_schema={},
    )
    fake_client = SimpleNamespace(_client=object(), get_collection=lambda _name: fake_info)
    assert "unindexed_filter_field" in codes(preflight_hybrid_search(fake_client, "agent_demo", "bm25", query_request=req))

    fake_info.payload_schema = {"tenant_id": object()}
    assert "unindexed_filter_field" not in codes(preflight_hybrid_search(fake_client, "agent_demo", "bm25", query_request=req))


def test_qpp_and_agent_loop_self_correction(client):
    seed_collections(client, remote=False)
    pts, report = agentic_retrieve(
        client,
        "agent_demo",
        "Inverse Document Frequency how often an item occurs in a collection",
        tenant_id="t_cloud",
        category="scale",
    )
    assert pts and not report.weak_retrieval
    assert all(p.payload["tenant_id"] == "t_cloud" for p in pts)

    res = hybrid_query(client, "agent_demo", "Inverse Document Frequency sparse vector", tenant_id="t_cloud")
    assert len(res.points) > 0 and res.points[0].id == 2
    res_boost = hybrid_query(client, "agent_demo", "Inverse Document Frequency sparse vector", tenant_id="t_cloud", boost_recency=True)
    assert len(res_boost.points) > 0


def test_preflight_formula_rescore_and_vector_validation(client):
    seed_collections(client, remote=False)
    formula_req = models.QueryRequest(
        prefetch=[
            models.Prefetch(
                prefetch=[
                    models.Prefetch(query=[0.1] * DENSE_DIM, using="dense", limit=20),
                    models.Prefetch(query=models.SparseVector(indices=[1], values=[1.0]), using="bm25", limit=20),
                ],
                query=models.FusionQuery(fusion=models.Fusion.DBSF),
                limit=10,
            )
        ],
        query=models.FormulaQuery(
            formula=models.SumExpression(sum=["$score", 0.1]),
        ),
        limit=5,
    )
    res_formula = preflight_hybrid_search(
        client,
        "agent_demo",
        "bm25",
        query_request=formula_req,
        bm25_avg_len=18.0,
        measured_avg_len=18.0,
        labeled_query_count=50,
    )
    assert "rescore_nested_fusion" in codes(res_formula)
    assert not any(f.level in {"error", "warning"} for f in res_formula)

    bad_vec_req = models.QueryRequest(
        prefetch=[
            models.Prefetch(query=[0.1] * (DENSE_DIM // 2), using="dense", limit=20),
            models.Prefetch(query=[0.1] * DENSE_DIM, using="missing_vec", limit=20),
        ],
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=10,
    )
    res_bad = preflight_hybrid_search(client, "agent_demo", "bm25", query_request=bad_vec_req)
    assert {"dense_dim_mismatch", "unknown_vector_name"} <= codes(res_bad)

    under_2x_req = models.QueryRequest(
        prefetch=[models.Prefetch(query=[0.1] * DENSE_DIM, using="dense", limit=15)],
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=10,
    )
    assert "undersized_prefetch_limit" in codes(
        preflight_hybrid_search(client, "agent_demo", "bm25", query_request=under_2x_req)
    )

    min_should_req = models.QueryRequest(
        query=[0.1] * DENSE_DIM,
        using="dense",
        filter=models.Filter(
            min_should=models.MinShould(
                conditions=[models.FieldCondition(key="unindexed_col", match=models.MatchValue(value="x"))],
                min_count=1,
            )
        ),
        limit=5,
    )
    fake_info = SimpleNamespace(
        status=models.CollectionStatus.GREEN,
        config=SimpleNamespace(
            params=SimpleNamespace(
                vectors={"dense": models.VectorParams(size=DENSE_DIM, distance=models.Distance.COSINE)},
                sparse_vectors={"bm25": models.SparseVectorParams(modifier=models.Modifier.IDF)},
            )
        ),
        payload_schema={},
    )
    fake_client = SimpleNamespace(_client=object(), get_collection=lambda _name: fake_info)
    assert "unindexed_filter_field" in codes(
        preflight_hybrid_search(fake_client, "agent_demo", "bm25", query_request=min_should_req)
    )


def test_evals_oracle_ceiling_and_validation():
    qrels = {"1": 1, "2": 2}
    assert oracle_ceiling(["9", "2", "1"], qrels, k=2) == pytest.approx(1.0)
    assert ndcg(["9", "2", "1"], qrels, k=2) < 1.0
    low, high = paired_interval([0.8, 0.9], [0.6, 0.7])
    assert low == pytest.approx(0.2) and high == pytest.approx(0.2)

    good = {"id": "q1", "dense": [0.1, 0.2], "sparse": {"indices": [1], "values": [0.5]}, "qrels": {"1": 1}}
    validate_queries([good], dense_size=2)
    with pytest.raises(ValueError):
        validate_queries([good], dense_size=3)


def test_url_resolution_and_cli_version(monkeypatch):
    monkeypatch.delenv("QDRANT_URL", raising=False)
    assert resolve_qdrant_url("") == "http://localhost:6333"
    monkeypatch.setenv("QDRANT_URL", "https://example.cloud.qdrant.io:6333")
    assert resolve_qdrant_url("") == "https://example.cloud.qdrant.io:6333"
    assert resolve_qdrant_url("http://127.0.0.1:6333") == "http://127.0.0.1:6333"

    with pytest.raises(SystemExit) as exc:
        cli_main(["--version"])
    assert exc.value.code == 0


def test_cli_end_to_end_check_and_sweep(tmp_path, monkeypatch):
    mem_client = QdrantClient(":memory:")
    seed_collections(mem_client, remote=False)

    # Prevent cli_main from closing our shared :memory: client between invocations
    orig_close = mem_client.close
    monkeypatch.setattr(mem_client, "close", lambda: None)
    monkeypatch.setattr(cli_mod, "QdrantClient", lambda *a, **kw: mem_client)

    try:
        artifacts = Path(__file__).resolve().parent.parent / "labs" / "artifacts"
        ok_out = tmp_path / "check_ok.json"
        cli_main([
            "check",
            "--url", "http://localhost:6333",
            "--collection", "agent_demo",
            "--sparse-name", "bm25",
            "--request", str(artifacts / "my-request.json"),
            "--bm25-avg-len", "18.0",
            "--measured-avg-len", "18.0",
            "--labeled-query-count", "50",
            "--output", str(ok_out),
        ])
        ok_data = json.loads(ok_out.read_text())
        assert not any(f["level"] in {"error", "warning"} for f in ok_data["preflight"])

        fail_out = tmp_path / "check_fail.json"
        with pytest.raises(SystemExit) as exc:
            cli_main([
                "check",
                "--url", "http://localhost:6333",
                "--collection", "agent_demo_broken",
                "--sparse-name", "bm25",
                "--request", str(artifacts / "bad-nested-fusion.json"),
                "--strict",
                "--output", str(fail_out),
            ])
        assert exc.value.code == 2
        fail_codes = {f["code"] for f in json.loads(fail_out.read_text())["preflight"]}
        assert {"idf_missing", "nested_fusion", "undersized_prefetch_limit", "fusion_threshold"} <= fail_codes

        sweep_out = tmp_path / "sweep.json"
        cli_main([
            "sweep",
            "--url", "http://localhost:6333",
            "--collection", "agent_demo",
            "--queries", str(artifacts / "dev.json"),
            "--depths", "5", "10",
            "--limit", "5",
            "--output", str(sweep_out),
        ])
        sweep_data = json.loads(sweep_out.read_text())
        assert sweep_data["sweep"]["query_count"] == 50
        assert len(sweep_data["sweep"]["runs"]) >= 3
        assert "mean_oracle_ceiling" in sweep_data["sweep"]["runs"][0]
        assert "p50_ms" in sweep_data["sweep"]["runs"][0]
        assert "p99_ms" in sweep_data["sweep"]["runs"][0]

        # Omitting --url falls back to QDRANT_URL / http://localhost:6333
        captured_urls = []

        def fake_client(*a, **kw):
            captured_urls.append(kw.get("url"))
            return mem_client

        monkeypatch.setattr(cli_mod, "QdrantClient", fake_client)
        monkeypatch.setenv("QDRANT_URL", "https://cluster.example.io:6333")
        default_url_out = tmp_path / "default_url.json"
        cli_main(["check", "--collection", "agent_demo", "--output", str(default_url_out)])
        assert captured_urls == ["https://cluster.example.io:6333"]

        # Missing --request file exits cleanly with code 1
        with pytest.raises(SystemExit) as missing_exc:
            cli_main(["check", "--collection", "agent_demo", "--request", str(tmp_path / "missing.json"), "--output", str(default_url_out)])
        assert missing_exc.value.code == 1
    finally:
        orig_close()


def test_cli_memory_offline_demo_mode(tmp_path):
    artifacts = Path(__file__).resolve().parent.parent / "labs" / "artifacts"
    ok_out = tmp_path / "mem_ok.json"
    cli_main([
        "check",
        "--memory",
        "--collection", "agent_demo",
        "--request", str(artifacts / "my-request.json"),
        "--bm25-avg-len", "18.0",
        "--measured-avg-len", "18.0",
        "--labeled-query-count", "50",
        "--strict",
        "--output", str(ok_out),
    ])
    assert json.loads(ok_out.read_text())["preflight"]

    fail_out = tmp_path / "mem_fail.json"
    with pytest.raises(SystemExit) as exc:
        cli_main([
            "check",
            "--memory",
            "--collection", "agent_demo_broken",
            "--request", str(artifacts / "bad-nested-fusion.json"),
            "--strict",
            "--output", str(fail_out),
        ])
    assert exc.value.code == 2

    sweep_out = tmp_path / "mem_sweep.json"
    cli_main([
        "sweep",
        "--memory",
        "--collection", "agent_scifact",
        "--queries", str(artifacts / "dev.json"),
        "--depths", "10", "20",
        "--limit", "5",
        "--output", str(sweep_out),
    ])
    assert json.loads(sweep_out.read_text())["sweep"]["query_count"] == 50

    # Unified single lab end-to-end steps run cleanly on real datasets
    step_seed(QdrantClient(":memory:"), remote=False)
    mem = QdrantClient(":memory:")
    try:
        step_seed(mem, remote=False)
        step_preflight(mem)
        step_query(mem)
        step_eval(mem)
    finally:
        mem.close()

    # Omitting --output prints JSON to stdout and exits 0 cleanly
    cli_main(["check", "--memory", "--collection", "agent_demo"])


def test_starter_skills_follow_agentskills_spec():
    root = Path(__file__).resolve().parent.parent
    skill_dirs = [
        root / ".agents" / "skills" / "my-qdrant-search-check",
        root / ".claude" / "skills" / "my-qdrant-search-check",
        root / ".claude" / "skills" / "qdrant-preflight-audit",
    ]
    for sdir in skill_dirs:
        skill_md = sdir / "SKILL.md"
        assert skill_md.exists(), f"Missing {skill_md}"
        lines = skill_md.read_text().splitlines()
        assert lines[0].strip() == "---" and "---" in lines[1:], f"Missing YAML frontmatter in {skill_md}"
        end_idx = lines[1:].index("---") + 1
        fm = dict(
            line.split(":", 1)
            for line in lines[1:end_idx]
            if ":" in line and not line.startswith(" ")
        )
        assert fm.get("name", "").strip() == sdir.name
        desc = fm.get("description", "").strip()
        assert 10 <= len(desc) <= 1024
        assert len(lines) < 500
    assert (root / ".agents" / "skills" / "my-qdrant-search-check" / "agents" / "openai.yaml").exists()
    assert (root / ".agents" / "skills" / "my-qdrant-search-check" / "scripts" / "verify_search.py").exists()
    assert (root / ".claude" / "skills" / "my-qdrant-search-check" / "references" / "CHECK_RULES.md").exists()
    for rel in (
        root / ".agents" / "skills" / "my-qdrant-search-check" / "SKILL.md",
        root / ".claude" / "skills" / "my-qdrant-search-check" / "SKILL.md",
    ):
        text = rel.read_text()
        assert "Error Recovery" in text and "verify_search.py" in text
