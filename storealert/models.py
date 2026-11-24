"""프로그램 전체에서 쓰는 데이터 모양."""

from dataclasses import dataclass

LEVEL_OK = "ok"
LEVEL_LOW = "low"   # 최소 재고량 이하
LEVEL_OUT = "out"   # 재고 0 (품절)


@dataclass(frozen=True)
class StockItem:
    product_id: int
    name: str
    amount: float
    min_stock: float

    @property
    def level(self):
        """현재 재고 수준을 판별한다.

        - min_stock이 0 이하이면 '최소 재고량을 설정하지 않은 상품'이므로 알림 대상이 아니다.
        - 재고가 0이면 품절, 최소 재고량 '이하'이면 부족.
          (Grocy 자체의 '부족' 표시는 '미만'이다. 우리 제안서는 '이하'로 정의했다.)
        """
        if self.min_stock <= 0:
            return LEVEL_OK
        if self.amount <= 0:
            return LEVEL_OUT
        if self.amount <= self.min_stock:
            return LEVEL_LOW
        return LEVEL_OK


def fmt_num(x):
    """5.0 -> '5', 2.5 -> '2.5'"""
    return str(int(x)) if float(x).is_integer() else str(x)
