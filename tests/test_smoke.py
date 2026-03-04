from pathlib import Path

from src.mining_dispatcher.dispatcher import Dispatcher


def test_dispatcher_dry_run_smoke(tmp_path: Path) -> None:
    fake_miner = tmp_path / "miners" / "trex" / "t-rex.exe"
    fake_miner.parent.mkdir(parents=True, exist_ok=True)
    fake_miner.write_text("", encoding="utf-8")

    cfg = {
        "dispatcher": {
            "mining_duration": 0.01,
            "cooldown_period": 0,
            "loop": False,
            "log_format": "csv",
            "report_file": "report_{date}.csv",
        },
        "miners": {
            "trex": {
                "executable": str(fake_miner.relative_to(tmp_path)).replace("\\", "/"),
                "algo_map": {"ETC": "etchash"},
            }
        },
        "pools": [
            {
                "name": "test_pool",
                "coin": "ETC",
                "url": "etc.2miners.com:1010",
                "wallet": "0xabc",
                "password": "x",
                "miner": "trex",
            }
        ],
    }

    app = Dispatcher(config=cfg, base_dir=str(tmp_path), dry_run=True)
    app.run(once=True)
