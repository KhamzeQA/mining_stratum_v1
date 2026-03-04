import csv
import json
from pathlib import Path

from src.mining_dispatcher.reporter import Reporter


def test_reporter_writes_csv(tmp_path: Path) -> None:
    report = tmp_path / "report.csv"
    rep = Reporter(report_file=report, log_format="csv")
    rep.log_event(event="Start", coin="ETC", pool_url="etc.2miners.com:1010")

    rows = list(csv.DictReader(report.read_text(encoding="utf-8").splitlines()))
    assert len(rows) == 1
    assert rows[0]["Event"] == "Start"
    assert rows[0]["Coin"] == "ETC"


def test_reporter_writes_json(tmp_path: Path) -> None:
    report = tmp_path / "report.json"
    rep = Reporter(report_file=report, log_format="json")
    rep.log_event(event="Stop", coin="RVN", pool_url="kp.unmineable.com:3333", duration=10)

    data = json.loads(report.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert data[0]["Event"] == "Stop"
    assert data[0]["Duration"] == 10
