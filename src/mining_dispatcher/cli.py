from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import List

from .config import load_config
from .constants import BASE_DIR, DATE_FORMAT, LOG_FORMAT
from .dispatcher import Dispatcher


def setup_logging(log_file: str) -> None:
    handlers: List[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(BASE_DIR / log_file, encoding="utf-8"))
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, datefmt=DATE_FORMAT, handlers=handlers)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mining Dispatcher — управление процессами майнинга по расписанию."
    )
    parser.add_argument("--config", default="config.yaml", help="Путь к YAML-конфигу")
    parser.add_argument("--once", action="store_true", help="Один проход по всем пулам")
    parser.add_argument("--dry-run", action="store_true", help="Симуляция без запуска майнеров")
    args = parser.parse_args()

    try:
        cfg = load_config(args.config)
    except (FileNotFoundError, ValueError) as exc:
        print(f"[ОШИБКА] {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    log_file = cfg.get("dispatcher", {}).get("log_file", "mining_dispatcher.log")
    setup_logging(log_file)
    if args.dry_run:
        logging.info("=== DRY-RUN режим: майнеры не будут запущены ===")

    app = Dispatcher(config=cfg, base_dir=str(Path(BASE_DIR)), dry_run=args.dry_run)
    app.run(once=args.once)
