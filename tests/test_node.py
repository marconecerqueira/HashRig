"""Cartão do node próprio (dados do Mempool local)."""

from minerador.sources.node import parse

DATA = {
    "backend": {"version": "3.3.2", "coreVersion": "/Satoshi:32.1.0/"},
    "blocks": [{"height": 100, "timestamp": 1000, "tx_count": 5, "difficulty": 2.0,
                "extras": {"pool": {"name": "Teste"}}}],
    "init": {"mempoolInfo": {"size": 7, "usage": 10, "maxmempool": 300}},
    "fees": {"fastestFee": 2, "hourFee": 1, "minimumFee": 0.2},
}


def test_cartao_do_node():
    n = parse(DATA, public_tip=102)
    assert (n["height"], n["behind"], n["core_version"], n["pending_txs"]) == (100, 2, "32.1.0", 7)
    assert n["block_pool"] == "Teste"
    assert n["network_hashrate"] is None  # fonte que falhou não derruba o cartão


def test_sem_blocos_nao_ha_cartao():
    assert parse({"blocks": None}) is None
    assert parse(DATA)["behind"] is None
