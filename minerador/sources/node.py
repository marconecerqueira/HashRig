"""O seu próprio node, lido pelo Mempool local (API REST, sem senha, só leitura)."""

from __future__ import annotations

import asyncio
import time

import httpx

PATHS = {
    "backend": "/api/v1/backend-info",
    "blocks": "/api/v1/blocks",
    "init": "/api/v1/init-data",
    "fees": "/api/v1/fees/precise",
    "difficulty": "/api/v1/difficulty-adjustment",
    "hashrate": "/api/v1/mining/hashrate/3d",
}


def parse(data: dict, public_tip: int | None = None) -> dict | None:
    """Monta o cartão do node; None quando não há nem a altura do último bloco."""
    blocks = data.get("blocks") or []
    if not blocks or blocks[0].get("height") is None:
        return None
    last = blocks[0]
    backend = data.get("backend") or {}
    mempool = (data.get("init") or {}).get("mempoolInfo") or {}
    fees = data.get("fees") or {}
    diff = data.get("difficulty") or {}
    extras = last.get("extras") or {}
    return {
        "height": last["height"],
        "block_time": last.get("timestamp"),
        "block_txs": last.get("tx_count"),
        "block_pool": (extras.get("pool") or {}).get("name"),
        "behind": max(0, public_tip - last["height"]) if public_tip else None,
        "core_version": (backend.get("coreVersion") or "").strip("/").replace("Satoshi:", "") or None,
        "mempool_version": backend.get("version"),
        "pending_txs": mempool.get("size"),
        "mempool_usage": mempool.get("usage"),
        "mempool_max": mempool.get("maxmempool"),
        "fee_fast": fees.get("fastestFee"),
        "fee_hour": fees.get("hourFee"),
        "fee_min": fees.get("minimumFee"),
        "difficulty": last.get("difficulty"),
        "retarget_change_pct": diff.get("difficultyChange"),
        "retarget_blocks": diff.get("remainingBlocks"),
        "retarget_time": diff.get("estimatedRetargetDate"),
        "network_hashrate": (data.get("hashrate") or {}).get("currentHashrate"),
    }


async def _get(client: httpx.AsyncClient, url: str):
    try:
        r = await client.get(url, timeout=6)
        r.raise_for_status()
        return r.json()
    except (httpx.HTTPError, ValueError):
        return None


async def fetch(client: httpx.AsyncClient, node_url: str, public_url: str) -> dict | None:
    t0 = time.perf_counter()
    values = await asyncio.gather(*(_get(client, node_url + p) for p in PATHS.values()))
    latency = (time.perf_counter() - t0) * 1000 / len(PATHS)
    data = dict(zip(PATHS, values))
    if data["blocks"] is None:
        return None
    tip = None
    if public_url != node_url:
        tip = await _get(client, f"{public_url}/api/blocks/tip/height")
    result = parse(data, tip if isinstance(tip, int) else None)
    if result:
        result["latency_ms"] = latency
    return result
