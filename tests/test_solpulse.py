"""Tests for SolPulse C++17 forensic bridge, story engine, and FastAPI routes."""

from fastapi.testclient import TestClient

from backend.main import app
from backend.math_bridge import analyze_moves_fast
from backend.story_engine import build_forensic_story

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["track"] == "Analytics, Data & Media"


def test_forensic_math_detects_alpha_surge_and_builds_story() -> None:
    sample = {
        "name": "ALPHA / SOL",
        "price_change_24h_pct": 42.5,
        "reserve_usd": 450_000.0,
        "volume_24h_usd": 1_200_000.0,
        "token_returns": [0.01] * 22 + [0.03, 0.14],
        "token_volumes": [40_000.0] * 22 + [80_000.0, 260_000.0],
        "sol_returns": [0.002] * 24,
        "buys_24h": 850.0,
        "sells_24h": 310.0,
    }
    res = analyze_moves_fast([sample])
    metrics = res["results"][0]
    assert metrics["catalyst_class"] == "ORGANIC_ALPHA_SURGE"
    assert metrics["return_z_score"] > 2.0
    assert metrics["buy_pressure_pct"] > 70.0

    story = build_forensic_story(sample, metrics)
    assert "ALPHA / SOL" in story["headline"]
    assert "CoinGecko API" in story["x_thread"]


def test_forensic_benchmark_endpoint() -> None:
    resp = client.get("/api/benchmark/forensics?batch_count=200")
    assert resp.status_code == 200
    body = resp.json()
    assert body["batch_count"] == 200
