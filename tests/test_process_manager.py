from src.mining_dispatcher import process_manager
from src.mining_dispatcher.process_manager import MinerProcess, SV2_LOCAL_URL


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


def test_stratum_v1_build_cmd_uses_pool_url() -> None:
    pool_cfg = {
        "name": "xmr_pool",
        "coin": "XMR",
        "url": "stratum+tcp://pool.supportxmr.com:3333",
        "wallet": "xmr:test",
        "password": "x",
        "miner": "xmrig",
    }
    miner_cfg = {
        "executable": "miners/xmrig/xmrig.exe",
        "algo_map": {"XMR": "rx/0"},
    }
    miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name="xmrig", dry_run=True)

    cmd = miner._build_cmd()

    assert "-o" in cmd
    assert cmd[cmd.index("-o") + 1] == "stratum+tcp://pool.supportxmr.com:3333"


def test_stratum_v2_build_cmd_uses_local_proxy_url() -> None:
    pool_cfg = {
        "name": "sv2_pool",
        "coin": "BTC",
        "protocol": "stratum_v2",
        "url": "stratum2+tcp://v2.stratum.braiins.com:3336",
        "wallet": "btc:test",
        "password": "x",
        "miner": "xmrig",
    }
    miner_cfg = {
        "executable": "miners/xmrig/xmrig.exe",
        "algo_map": {"BTC": "rx/0"},
    }
    miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name="xmrig", dry_run=True)

    cmd = miner._build_cmd()

    assert "-o" in cmd
    assert cmd[cmd.index("-o") + 1] == SV2_LOCAL_URL


def test_stratum_v2_proxy_cmd_uses_config_file() -> None:
    pool_cfg = {
        "name": "sv2_pool",
        "coin": "BTC",
        "protocol": "stratum_v2",
        "url": "stratum2+tcp://v2.stratum.braiins.com:3336",
        "wallet": "btc:test",
        "password": "x",
        "miner": "xmrig",
    }
    miner_cfg = {
        "executable": "miners/xmrig/xmrig.exe",
        "algo_map": {"BTC": "rx/0"},
    }
    miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name="xmrig", dry_run=True)

    assert miner._build_proxy_cmd() == ["./stratum2-proxy", "-c", "proxy-config.toml"]


def test_stratum_v2_proxy_config_uses_upstream_host_and_port(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(process_manager, "BASE_DIR", tmp_path)
    pool_cfg = {
        "name": "sv2_pool",
        "coin": "BTC",
        "protocol": "stratum_v2",
        "url": "stratum2+tcp://v2.stratum.braiins.com:3336",
        "wallet": "btc:test",
        "password": "x",
        "miner": "xmrig",
    }
    miner_cfg = {
        "executable": "miners/xmrig/xmrig.exe",
        "algo_map": {"BTC": "rx/0"},
    }
    miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name="xmrig", dry_run=True)

    config_path = miner._write_proxy_config()

    assert config_path == tmp_path / "proxy-config.toml"
    assert config_path.read_text(encoding="utf-8") == (
        'downstream_address = "127.0.0.1"\n'
        "downstream_port = 3333\n"
        "min_supported_version = 2\n"
        "max_supported_version = 2\n"
        "downstream_extranonce2_size = 4\n"
        "\n"
        "[upstream]\n"
        'address = "v2.stratum.braiins.com"\n'
        "port = 3336\n"
        'authority_pubkey = "9awtMD5KQgvRUh2yFbjVeT7b6hjipWcAsQHd6wEhgtDT9soosna"\n'
    )


def test_stop_removes_proxy_config(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(process_manager, "BASE_DIR", tmp_path)
    pool_cfg = {
        "name": "sv2_pool",
        "coin": "BTC",
        "protocol": "stratum_v2",
        "url": "stratum2+tcp://v2.stratum.braiins.com:3336",
        "wallet": "btc:test",
        "password": "x",
        "miner": "xmrig",
    }
    miner_cfg = {
        "executable": "miners/xmrig/xmrig.exe",
        "algo_map": {"BTC": "rx/0"},
    }
    miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name="xmrig", dry_run=True)
    config_path = tmp_path / "proxy-config.toml"
    config_path.write_text("stale config", encoding="utf-8")

    miner.stop()

    assert not config_path.exists()
