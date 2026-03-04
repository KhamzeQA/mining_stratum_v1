from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

CSV_FIELDS = [
    "Timestamp",
    "Event",
    "Coin",
    "Pool URL",
    "Inner Src IP",
    "Src IP",
    "Src Port",
    "Dst IP",
    "Dst Port",
    "Duration",
]

CONN_POLL_INTERVAL = 2
CONN_POLL_ATTEMPTS = 10
TERM_WAIT_TIMEOUT = 5
