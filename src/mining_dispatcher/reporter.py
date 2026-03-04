from __future__ import annotations

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from .constants import CSV_FIELDS, DATE_FORMAT


class Reporter:
    def __init__(self, report_file: str | Path, log_format: str = "csv") -> None:
        self.report_file = Path(report_file)
        self.log_format = log_format.lower()
        self._ensure_csv_header()

    def _ensure_csv_header(self) -> None:
        if self.log_format != "csv":
            return
        if not self.report_file.exists() or self.report_file.stat().st_size == 0:
            with self.report_file.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
                writer.writeheader()

    def log_event(
        self,
        event: str,
        coin: str,
        pool_url: str,
        inner_ip: str = "N/A",
        src_ip: str = "N/A",
        src_port: Any = "N/A",
        dst_ip: str = "N/A",
        dst_port: Any = "N/A",
        duration: Any = "",
    ) -> None:
        row = {
            "Timestamp": datetime.now().strftime(DATE_FORMAT),
            "Event": event,
            "Coin": coin,
            "Pool URL": pool_url,
            "Inner Src IP": inner_ip,
            "Src IP": src_ip,
            "Src Port": src_port if src_port is not None else "N/A",
            "Dst IP": dst_ip,
            "Dst Port": dst_port if dst_port is not None else "N/A",
            "Duration": duration,
        }
        logging.info("[%s] %s | %s | pool=%s | duration=%s", event, coin, pool_url, dst_ip, duration)

        if self.log_format == "csv":
            self._write_csv(row)
        else:
            self._write_json(row)

    def _write_csv(self, row: Dict[str, Any]) -> None:
        with self.report_file.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
            writer.writerow(row)

    def _write_json(self, row: Dict[str, Any]) -> None:
        records: List[Dict[str, Any]] = []
        if self.report_file.exists() and self.report_file.stat().st_size > 0:
            try:
                with self.report_file.open("r", encoding="utf-8") as fh:
                    records = json.load(fh)
            except (json.JSONDecodeError, OSError):
                records = []
        records.append(row)
        with self.report_file.open("w", encoding="utf-8") as fh:
            json.dump(records, fh, ensure_ascii=False, indent=2)
