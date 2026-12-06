"""SolPulse FastAPI Backend: Mathematical 'Why Did It Move?' & Solana Sector Story Engine."""

from __future__ import annotations

from pathlib import Path
import time

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.coingecko_client import (
    fetch_pool_ohlcv_and_sol_benchmark,
    fetch_solana_sector_rotation,
    fetch_trending_solana_pools,
)
from backend.math_bridge import analyze_moves_fast
from backend.story_engine import build_forensic_story

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_HTML = ROOT_DIR / "frontend" / "index.html"

app = FastAPI(
    title="SolPulse API",
    description="Mathematical 'Why Did It Move?' & Solana Narrative Analytics Engine",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
async def serve_home() -> FileResponse:
    return FileResponse(FRONTEND_HTML)


@app.get("/api/health")
async def health() -> dict[str, object]:
    return {
        "status": "ok",
        "service": "solpulse",
        "track": "Analytics, Data & Media",
        "data_provider": "CoinGecko Analyst API",
    }


@app.get("/api/trending-pools")
async def trending_pools() -> dict[str, object]:
    try:
        pools = await fetch_trending_solana_pools(limit=12)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"CoinGecko trending error: {exc}") from exc
    return {"count": len(pools), "pools": pools}


@app.get("/api/forensics/{pool_address}")
async def pool_forensics(pool_address: str) -> dict[str, object]:
    try:
        data = await fetch_pool_ohlcv_and_sol_benchmark(pool_address)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"CoinGecko OHLCV lookup failed: {exc}") from exc

    if len(data["token_returns"]) < 2:
        raise HTTPException(status_code=404, detail="Insufficient hourly OHLCV candles for forensic math.")

    cpp_out = analyze_moves_fast([data])
    metrics = cpp_out["results"][0]
    story = build_forensic_story(data, metrics)

    return {
        "pool_address": data["pool_address"],
        "name": data["name"],
        "price_usd": data["price_usd"],
        "reserve_usd": data["reserve_usd"],
        "volume_24h_usd": data["volume_24h_usd"],
        "price_change_24h_pct": data["price_change_24h_pct"],
        "engine": cpp_out["engine"],
        "cpp_elapsed_ms": cpp_out["elapsed_ms"],
        "cpp_elapsed_us": cpp_out["elapsed_us"],
        "metrics": metrics,
        "story": story,
        "candles": data["candles"],
    }


@app.get("/api/sectors")
async def sector_rotation() -> dict[str, object]:
    try:
        sectors = await fetch_solana_sector_rotation(limit=12)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"CoinGecko categories error: {exc}") from exc
    return {"count": len(sectors), "sectors": sectors}


@app.get("/api/benchmark/forensics")
async def benchmark_forensics(batch_count: int = Query(5000, ge=100, le=10000)) -> dict[str, object]:
    """Benchmark C++17 batch OLS beta/Z-score/Amihud forensic math vs Python loop."""
    sample = {
        "token_returns": [0.01 * ((k % 5) - 2) for k in range(24)],
        "token_volumes": [120_000.0 + k * 5_000.0 for k in range(24)],
        "sol_returns": [0.005 * ((k % 3) - 1) for k in range(24)],
        "buys_24h": 340.0,
        "sells_24h": 210.0,
    }
    items = [sample for _ in range(batch_count)]
    cpp_res = analyze_moves_fast(items)

    t0 = time.perf_counter()
    for it in items:
        tr = it["token_returns"]
        sr = it["sol_returns"]
        mr = sum(tr) / 24.0
        ms = sum(sr) / 24.0
        cov = sum((tr[k] - mr) * (sr[k] - ms) for k in range(24))
        var_s = sum((sr[k] - ms) ** 2 for k in range(24))
        _ = cov / max(1e-12, var_s)
    py_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "batch_count": batch_count,
        "engine": cpp_res["engine"],
        "cpp_elapsed_ms": cpp_res["elapsed_ms"],
        "cpp_elapsed_us": cpp_res["elapsed_us"],
        "python_loop_ms": round(py_ms, 3),
        "sample_class": cpp_res["results"][0]["catalyst_class"],
    }
