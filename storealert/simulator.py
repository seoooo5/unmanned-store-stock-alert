"""랜덤 소비 시뮬레이터 (바코드 스캔 대신 판매를 흉내 낸다).

무인 매장에서 손님이 물건을 사 가면 재고가 줄어든다. 실제 바코드 입력 대신,
무작위로 상품과 수량을 골라 Grocy의 '소비(consume)' API를 호출해 재고를 줄인다.
random.Random(seed)를 쓰므로 같은 seed면 같은 순서로 재현된다. (재현 가능한 실험)
"""

import time

from .eventlog import SIM_COLUMNS, EventLog, iso
from .models import LEVEL_OK


class Simulator:
    def __init__(self, grocy, rng, max_quantity=3, log=None, clock=time.time):
        self.grocy = grocy
        self.rng = rng
        self.max_quantity = max(1, int(max_quantity))
        self.log = log  # EventLog 또는 None
        self.clock = clock

    def _record(self, event, item, change, before, after):
        if self.log is None:
            return
        now = self.clock()
        self.log.append(
            time=iso(now), epoch=f"{now:.3f}", event=event, product_id=item.product_id,
            name=item.name, change=change, before=before, after=after, min_stock=item.min_stock,
        )

    def step(self):
        """판매 1건을 발생시킨다. 재고가 있는 상품이 없으면 None."""
        items = [i for i in self.grocy.get_inventory() if i.amount > 0]
        if not items:
            return None
        item = self.rng.choice(items)
        qty = self.rng.randint(1, self.max_quantity)
        qty = min(qty, int(item.amount)) if item.amount >= 1 else item.amount
        self.grocy.consume(item.product_id, qty)
        after = item.amount - qty
        self._record("consume", item, -qty, item.amount, after)
        return {"item": item, "quantity": qty, "after": after}

    def restock(self, amount=None):
        """부족/품절 상품을 보충한다. amount가 없으면 '최소 재고량의 2배'가 되도록 채운다."""
        done = []
        for item in self.grocy.get_inventory():
            if item.level == LEVEL_OK:
                continue
            add = amount if amount is not None else max(1, item.min_stock * 2 - item.amount)
            self.grocy.add(item.product_id, add)
            self._record("restock", item, add, item.amount, item.amount + add)
            done.append((item, add))
        return done
