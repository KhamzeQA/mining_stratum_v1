from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import yaml

SUPPORTED_POOL_PROTOCOLS = {"stratum_v1", "stratum_v2"}


def load_config(path: str | Path) -> Dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Конфиг не найден: {config_path}")
    with config_path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    validate_config(data)
    return data


def validate_config(cfg: Dict[str, Any]) -> None:
    if not isinstance(cfg, dict):
        raise ValueError("Некорректный формат config.yaml: ожидается YAML-объект.")

    required_top = {"dispatcher", "miners", "pools"}
    missing = required_top - set(cfg.keys())
    if missing:
        raise ValueError(f"В конфиге отсутствуют секции: {missing}")
    if not cfg.get("pools"):
        raise ValueError("Список pools пуст — добавьте хотя бы один пул.")

    for i, pool in enumerate(cfg["pools"]):
        for key in ("name", "coin", "url", "wallet", "miner"):
            if key not in pool:
                raise ValueError(f"Пул #{i} не содержит обязательного поля '{key}'")
        protocol = pool.setdefault("protocol", "stratum_v1")
        if protocol not in SUPPORTED_POOL_PROTOCOLS:
            raise ValueError(
                f"Пул '{pool['name']}': неподдерживаемый protocol='{protocol}'. "
                f"Допустимые значения: {sorted(SUPPORTED_POOL_PROTOCOLS)}"
            )
        if pool["miner"] not in cfg["miners"]:
            raise ValueError(
                f"Пул '{pool['name']}': майнер '{pool['miner']}' "
                f"не объявлен в секции miners."
            )


def render_report_filename(pattern: str) -> str:
    now = datetime.now()
    return pattern.format(
        date=now.strftime("%Y%m%d"),
        datetime=now.strftime("%Y%m%d_%H%M%S"),
    )
