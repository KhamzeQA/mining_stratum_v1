from pathlib import Path

import pytest
import yaml

from src.mining_dispatcher.config import load_config, render_report_filename, validate_config


def _minimal_config() -> dict:
    return {
        "dispatcher": {"mining_duration": 1, "cooldown_period": 0, "loop": False},
        "miners": {"trex": {"executable": "miners/trex/t-rex.exe", "algo_map": {"ETC": "etchash"}}},
        "pools": [
            {
                "name": "p1",
                "coin": "ETC",
                "url": "etc.2miners.com:1010",
                "wallet": "0xabc",
                "miner": "trex",
            }
        ],
    }


def test_validate_config_ok() -> None:
    cfg = _minimal_config()
    validate_config(cfg)
    assert cfg["pools"][0]["protocol"] == "stratum_v1"


def test_validate_config_accepts_stratum_v2_protocol() -> None:
    cfg = _minimal_config()
    cfg["pools"][0]["protocol"] = "stratum_v2"
    cfg["pools"][0]["url"] = "stratum2+tcp://v2.stratum.braiins.com:3336"
    validate_config(cfg)


def test_validate_config_rejects_unknown_protocol() -> None:
    cfg = _minimal_config()
    cfg["pools"][0]["protocol"] = "stratum_v3"
    with pytest.raises(ValueError):
        validate_config(cfg)


def test_validate_config_missing_section() -> None:
    cfg = _minimal_config()
    cfg.pop("miners")
    with pytest.raises(ValueError):
        validate_config(cfg)  # type: ignore[arg-type]


def test_validate_config_missing_pool_field() -> None:
    cfg = _minimal_config()
    cfg["pools"][0].pop("wallet")
    with pytest.raises(ValueError):
        validate_config(cfg)


def test_load_config_from_file(tmp_path: Path) -> None:
    cfg = _minimal_config()
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    loaded = load_config(path)
    assert loaded["pools"][0]["name"] == "p1"


def test_render_report_filename_tokens() -> None:
    filename = render_report_filename("mining_report_{date}_{datetime}.csv")
    assert filename.startswith("mining_report_")
    assert filename.endswith(".csv")
    assert "{date}" not in filename and "{datetime}" not in filename
