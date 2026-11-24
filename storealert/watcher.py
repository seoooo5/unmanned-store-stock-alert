"""재고를 한 번 조회하고 필요하면 알림을 보내는 감시기 (주기적 조회의 '1회분')."""

import time

from .alert_logic import build_message
from .eventlog import ALERT_COLUMNS, EventLog, iso


class Watcher:
    def __init__(self, grocy, ntfy, engine, alert_log=None, clock=time.time):
        self.grocy = grocy
        self.ntfy = ntfy
        self.engine = engine
        self.alert_log = alert_log  # EventLog 또는 None
        self.clock = clock

    def poll_once(self):
        """재고 조회 -> 판별 -> (필요 시) 알림 전송. (조회한 목록, 보낸 알림 목록)을 돌려준다.

        ntfy 전송이 실패하면 예외가 그대로 올라가고, 상태는 '알렸다'로 기록되지 않는다.
        """
        items = self.grocy.get_inventory()
        now = self.clock()
        alerts = self.engine.evaluate(items, now)
        if alerts:
            title, body, priority, tags = build_message(alerts)
            self.ntfy.publish(title, body, priority=priority, tags=tags)
            sent_at = self.clock()
            self.engine.commit(alerts, sent_at)
            if self.alert_log is not None:
                for a in alerts:
                    self.alert_log.append(
                        time=iso(sent_at), epoch=f"{sent_at:.3f}", product_id=a.item.product_id,
                        name=a.item.name, level=a.level, amount=a.item.amount,
                        min_stock=a.item.min_stock, reason=a.reason,
                    )
        else:
            self.engine.state.save()
        return items, alerts
