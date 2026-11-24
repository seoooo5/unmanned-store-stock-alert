"""서버 없이 돌려 보기 위한 가짜 Grocy / 가짜 ntfy (데모와 테스트용)."""

from .http_util import ApiError
from .models import StockItem

DEMO_PRODUCTS = [
    # (이름, 최소 재고량, 처음 재고)
    ("콜라", 5, 12),
    ("생수", 10, 20),
    ("과자", 5, 10),
    ("라면", 6, 12),
    ("아이스크림", 8, 16),
    ("캔커피", 4, 8),
]


class FakeGrocy:
    """GrocyClient와 같은 메서드를 메모리 위에서 흉내 낸다."""

    def __init__(self, products=None):
        self._items = {}
        for i, (name, min_stock, start) in enumerate(products if products is not None else DEMO_PRODUCTS, 1):
            self._items[i] = {"name": name, "min": float(min_stock), "amount": float(start)}

    def check_connection(self):
        return True

    def get_inventory(self):
        return [StockItem(pid, d["name"], d["amount"], d["min"]) for pid, d in self._items.items()]

    def consume(self, product_id, amount):
        d = self._items[int(product_id)]
        if amount > d["amount"]:
            raise ApiError("재고보다 많이 소비할 수 없습니다", status=400)
        d["amount"] -= amount

    def add(self, product_id, amount):
        self._items[int(product_id)]["amount"] += amount


class FakeNtfy:
    """보낸 알림을 목록에 모아 두고 화면에도 보여 준다."""

    def __init__(self, echo=True, fail_times=0):
        self.messages = []
        self.echo = echo
        self.fail_times = fail_times  # 앞의 n번은 일부러 실패 (재전송 테스트용)

    def publish(self, title, message, priority=3, tags=None):
        if self.fail_times > 0:
            self.fail_times -= 1
            raise ApiError("ntfy 연결 실패(가짜)")
        self.messages.append({"title": title, "message": message, "priority": priority, "tags": list(tags or [])})
        if self.echo:
            print(f"  📲 [ntfy 알림 p{priority}] {title}")
            for line in message.splitlines():
                print(f"       {line}")
