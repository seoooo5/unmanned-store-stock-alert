"""CSV 이벤트 기록. 검증(알림 지연, 누락 건수) 계산에 쓴다."""

import csv
from datetime import datetime
from pathlib import Path

SIM_COLUMNS = ["time", "epoch", "event", "product_id", "name", "change", "before", "after", "min_stock"]
ALERT_COLUMNS = ["time", "epoch", "product_id", "name", "level", "amount", "min_stock", "reason"]


def iso(epoch):
    return datetime.fromtimestamp(epoch).isoformat(timespec="seconds")


class EventLog:
    def __init__(self, path, columns):
        self.path = Path(path)
        self.columns = columns

    def append(self, **row):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        is_new = not self.path.is_file() or self.path.stat().st_size == 0
        with self.path.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=self.columns)
            if is_new:
                w.writeheader()
            w.writerow({c: row.get(c, "") for c in self.columns})


def read_rows(path):
    p = Path(path)
    if not p.is_file():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
