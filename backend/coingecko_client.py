"""CoinGecko Analyst API client for Solana pool OHLCV, SOL benchmark returns & sector categories."""

from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

COINGECKO_BASE = "https://pro-api.coingecko.com/api/v3"


def _headers() -> dict[str, str]:
    key = os.getenv("COINGECKO_API_KEY", "").strip()
    return {"x-cg-pro-api-key": key} if key else {}


async def fetch_trending_solana_pools(limit: int = 12) -> list[dict[str, Any]]:
    """Fetch top trending Solana pools with price change, volume & buy/sell counts."""
    url = f"{COINGECKO_BASE}/onchain/networks/solana/trending_pools"
    async with httpx.AsyncClient(timeout=12.0) as client:
        resp = await client.get(url, headers=_headers())
        resp.raise_for_status()
        raw = resp.json().get("data", [])[:limit]

    pools: list[dict[str, Any]] = []
    for item in raw:
        attrs = item.get("attributes", {}) or {}
        vol = attrs.get("volume_usd", {}) or {}
        pc = attrs.get("price_change_percentage", {}) or {}
        txns = (attrs.get("transactions", {}) or {}).get("h24", {}) or {}
        rels = item.get("relationships", {}) or {}
        dex_id = (rels.get("dex", {}).get("data", {}) or {}).get("id", "solana-dex")
        pools.append(
            {
                "pool_address": attrs.get("address", ""),
                "name": attrs.get("name", "POOL"),
                "dex": dex_id,
                "price_usd": float(attrs.get("base_token_price_usd") or 0.0),
                "reserve_usd": float(attrs.get("reserve_in_usd") or 0.0),
                "volume_24h_usd": float(vol.get("h24") or 0.0),
                "price_change_24h_pct": float(pc.get("h24") or 0.0),
                "buys_24h": int(txns.get("buys") or 0),
                "sells_24h": int(txns.get("sells") or 0),
            }
        )
    return pools


async def fetch_pool_ohlcv_and_sol_benchmark(pool_address: str) -> dict[str, Any]:
    """Fetch 24h hourly OHLCV for a Solana pool alongside SOL's hourly benchmark."""
    pool_url = f"{COINGECKO_BASE}/onchain/networks/solana/pools/{pool_address.strip()}/ohlcv/hour"
    pool_info_url = f"{COINGECKO_BASE}/onchain/networks/solana/pools/{pool_address.strip()}"
    sol_chart_url = f"{COINGECKO_BASE}/coins/solana/market_chart"

    async with httpx.AsyncClient(timeout=12.0) as client:
        ohlcv_task = client.get(pool_url, headers=_headers(), params={"limit": "25"})
        info_task = client.get(pool_info_url, headers=_headers())
        sol_task = client.get(sol_chart_url, headers=_headers(), params={"vs_currency": "usd", "days": "1"})
        ohlcv_resp, info_resp, sol_resp = await asyncio.gather(ohlcv_task, info_task, sol_task)

    ohlcv_resp.raise_for_status()
    raw_candles = ohlcv_resp.json().get("data", {}).get("attributes", {}).get("ohlcv_list", []) or []
    raw_candles = list(reversed(raw_candles))[-25:]

    candles: list[dict[str, Any]] = []
    for c in raw_candles:
        if len(c) >= 6:
            candles.append(
                {
                    "ts": int(c[0]),
                    "open": float(c[1]),
                    "high": float(c[2]),
                    "low": float(c[3]),
                    "close": float(c[4]),
                    "volume": float(c[5]),
                }
            )

    token_returns: list[float] = []
    token_volumes: list[float] = []
    for i in range(1, len(candles)):
        prev_c = max(1e-12, candles[i - 1]["close"])
        ret = (candles[i]["close"] - prev_c) / prev_c
        token_returns.append(ret)
        token_volumes.append(candles[i]["volume"])

    sol_returns: list[float] = []
    if sol_resp.status_code == 200:
        sol_prices = [float(p[1]) for p in (sol_resp.json().get("prices") or [])]
        if len(sol_prices) >= len(token_returns) + 1:
            step = max(1, len(sol_prices) // (len(token_returns) + 1))
            sampled = sol_prices[::step][-(len(token_returns) + 1) :]
            for i in range(1, len(sampled)):
                sol_returns.append((sampled[i] - sampled[i - 1]) / max(1e-12, sampled[i - 1]))

    while len(sol_returns) < len(token_returns):
        sol_returns.append(0.0)

    meta_attrs: dict[str, Any] = {}
    if info_resp.status_code == 200:
        meta_attrs = info_resp.json().get("data", {}).get("attributes", {}) or {}
    txns = (meta_attrs.get("transactions", {}) or {}).get("h24", {}) or {}

    return {
        "pool_address": pool_address.strip(),
        "name": meta_attrs.get("name", pool_address[:10]),
        "price_usd": float(meta_attrs.get("base_token_price_usd") or (candles[-1]["close"] if candles else 0.0)),
        "reserve_usd": float(meta_attrs.get("reserve_in_usd") or 0.0),
        "volume_24h_usd": float((meta_attrs.get("volume_usd") or {}).get("h24") or sum(token_volumes)),
        "price_change_24h_pct": float((meta_attrs.get("price_change_percentage") or {}).get("h24") or 0.0),
        "buys_24h": int(txns.get("buys") or 0),
        "sells_24h": int(txns.get("sells") or 0),
        "candles": candles[-24:],
        "token_returns": token_returns[:24],
        "token_volumes": token_volumes[:24],
        "sol_returns": sol_returns[: len(token_returns)][:24],
    }


async def fetch_solana_sector_rotation(limit: int = 12) -> list[dict[str, Any]]:
    """Fetch CoinGecko categories sorted by 24h market-cap rotation."""
    url = f"{COINGECKO_BASE}/coins/categories"
    async with httpx.AsyncClient(timeout=12.0) as client:
        resp = await client.get(url, headers=_headers(), params={"order": "market_cap_change_24h_desc"})
        resp.raise_for_status()
        raw = resp.json()

    solana_first = [
        c for c in raw
        if any(k in str(c.get("name", "")).lower() for k in ("solana", "ai", "depin", "rwa", "meme", "dex"))
    ]
    selected = (solana_first or raw)[:limit]
    return [
        {
            "id": c.get("id", ""),
            "name": c.get("name", ""),
            "market_cap_usd": float(c.get("market_cap") or 0.0),
            "market_cap_change_24h": round(float(c.get("market_cap_change_24h") or 0.0), 2),
            "volume_24h_usd": float(c.get("volume_24h") or 0.0),
        }
        for c in selected
    ]
