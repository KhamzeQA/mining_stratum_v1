from src.mining_dispatcher.process_manager import MinerProcess


def test_xmrig_btc_algo_fallback_to_xmr() -> None:
    pool_cfg = {
        "name": "btc_pool",
        "coin": "BTC",
        "url": "stratum+tcp://rx.unmineable.com:80",
        "wallet": "BTC:test",
        "password": "x",
        "miner": "xmrig",
    }
    miner_cfg = {
        "executable": "miners/xmrig/xmrig.exe",
        "algo_map": {"XMR": "rx/0"},
    }
    miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name="xmrig", dry_run=True)
    assert miner._get_algo() == "rx/0"


def test_xmrig_btc_algo_direct_mapping() -> None:
    pool_cfg = {
        "name": "btc_pool",
        "coin": "BTC",
        "url": "stratum+tcp://rx.unmineable.com:80",
        "wallet": "BTC:test",
        "password": "x",
        "miner": "xmrig",
    }
    miner_cfg = {
        "executable": "miners/xmrig/xmrig.exe",
        "algo_map": {"BTC": "rx/0", "XMR": "rx/0"},
    }
    miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name="xmrig", dry_run=True)
    assert miner._get_algo() == "rx/0"
