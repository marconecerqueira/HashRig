"""Testes da descoberta automática de máquinas na rede local pelo Collector."""

from __future__ import annotations

import asyncio
import ipaddress

from minerador.collector import Collector
from minerador.config import Config, MinerConfig, PoolConfig


def test_discover_lan_promotes_pool_only_and_adds_new_miner(monkeypatch):
    cfg = Config(
        miners=[
            MinerConfig(id="bitaxe", name="Bitaxe", type="pool_only", pool="defi", worker="MMcoin"),
        ],
        pools={
            "defi": PoolConfig(id="defi", type="defisurfers", address="1PgS", base_url="https://pool.defisurfers.xyz"),
        },
    )
    col = Collector(cfg)

    async def fake_scan(_net):
        return [
            {
                "type": "axeos",
                "host": "10.0.0.11",
                "name": "Axe87",
                "worker": "MMcoin",
                "pool_url": "pool.defisurfers.xyz",
            },
            {
                "type": "axeos",
                "host": "10.0.0.12",
                "name": "Magicminer",
                "worker": "MagicMiner",
                "pool_url": "pool.defisurfers.xyz",
            },
        ]

    polled = []

    async def fake_poll_local():
        polled.append([m.id for m in cfg.miners])

    monkeypatch.setattr("minerador.discover.local_network", lambda: ipaddress.ip_network("10.0.0.0/24"))
    monkeypatch.setattr("minerador.discover.scan", fake_scan)
    monkeypatch.setattr(col, "poll_local_once", fake_poll_local)

    asyncio.run(col.discover_lan_once())

    assert cfg.miners[0].type == "axeos"
    assert cfg.miners[0].host == "10.0.0.11"
    assert cfg.miners[0].port == 80

    assert len(cfg.miners) == 2
    mm = cfg.miners[1]
    assert mm.id == "magicminer"
    assert mm.type == "axeos"
    assert mm.host == "10.0.0.12"
    assert mm.pool == "defi"
    assert mm.worker == "MagicMiner"
    assert polled == [["bitaxe", "magicminer"]]
