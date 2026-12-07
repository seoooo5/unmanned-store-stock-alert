"""알림을 보낼지 말지 판단하는 핵심 로직 (이 프로젝트에서 팀이 직접 만든 부분).

규칙
 1. 재고가 최소 재고량 '이하'로 처음 떨어지면 알림을 보낸다.
 2. 이미 '부족'으로 알린 상품이 '품절(0)'이 되면 한 번 더 알린다.
 3. 같은 상태가 계속되면 다시 알리지 않는다. (remind_after_sec > 0 이면 그 시간 뒤 재알림)
 4. 재고가 다시 최소 재고량을 넘으면 기록을 지운다. 나중에 또 떨어지면 다시 알린다.
 5. ntfy 전송이 실패하면 '알렸다'고 기록하지 않는다. (다음 조회에서 다시 시도 -> 알림 누락 방지)
"""

import json
from pathlib import Path

from .models import LEVEL_LOW, LEVEL_OK, LEVEL_OUT, fmt_num

REASON_NEW = "new"
REASON_WORSE = "worse"
REASON_REMIND = "remind"


class Alert:
    def __init__(self, item, reason):
        self.item = item
        self.level = item.level
        self.reason = reason


class AlertState:
    """어떤 상품을 언제 어떤 수준으로 알렸는지 기억한다. path가 있으면 JSON 파일로 저장한다."""

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.entries = {}
        if self.path and self.path.is_file():
            try:
                self.entries = json.loads(self.path.read_text(encoding="utf-8"))
            except ValueError:
                self.entries = {}  # 파일이 깨졌으면 처음부터 다시 시작

    def get(self, product_id):
        return self.entries.get(str(product_id))

    def set(self, product_id, level, ts):
        self.entries[str(product_id)] = {"level": level, "ts": ts}

    def remove(self, product_id):
        self.entries.pop(str(product_id), None)

    def save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.entries, ensure_ascii=False, indent=2), encoding="utf-8")


class AlertEngine:
    def __init__(self, state, remind_after_sec=0.0):
        self.state = state
        self.remind_after_sec = remind_after_sec

    def evaluate(self, items, now):
        """이번 조회 결과에서 보내야 할 Alert 목록을 돌려준다. (아직 '알렸다'고 기록하지 않는다)"""
        alerts = []
        for it in items:
            lvl = it.level
            prev = self.state.get(it.product_id)
            if lvl == LEVEL_OK:
                if prev is not None:
                    self.state.remove(it.product_id)  # 회복
                continue
            if prev is None:
                alerts.append(Alert(it, REASON_NEW))
            elif lvl == LEVEL_OUT and prev["level"] == LEVEL_LOW:
                alerts.append(Alert(it, REASON_WORSE))
            elif lvl == LEVEL_LOW and prev["level"] == LEVEL_OUT:
                self.state.set(it.product_id, LEVEL_LOW, prev["ts"])  # 일부 보충: 알림 없이 상태만 갱신
            elif self.remind_after_sec > 0 and now - prev["ts"] >= self.remind_after_sec:
                alerts.append(Alert(it, REASON_REMIND))
        return alerts

    def commit(self, alerts, now):
        """알림 전송에 성공한 뒤 호출한다."""
        for a in alerts:
            self.state.set(a.item.product_id, a.level, now)
        self.state.save()


def build_message(alerts):
    """Alert 목록을 ntfy 알림(제목, 본문, 우선순위, 태그)으로 바꾼다."""
    any_out = any(a.level == LEVEL_OUT for a in alerts)
    title = f"재고 부족 {len(alerts)}건" + (" (품절 포함)" if any_out else "")
    lines = []
    for a in alerts:
        label = "품절" if a.level == LEVEL_OUT else "부족"
        hint = max(a.item.min_stock * 2 - a.item.amount, 0)
        lines.append(f"[{label}] {a.item.name}: {fmt_num(a.item.amount)}개 (최소 {fmt_num(a.item.min_stock)}개) 권장 보충 {fmt_num(hint)}개")
    priority = 4 if any_out else 3
    tags = ["rotating_light"] if any_out else ["warning"]
    return title, "\n".join(lines), priority, tags
