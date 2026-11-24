"""Grocy REST API 클라이언트.

사용하는 API (Grocy 공식 OpenAPI 문서 기준):
  - 인증: 요청 헤더 GROCY-API-KEY
  - GET  /api/objects/products          : 전체 상품 (이름, min_stock_amount 포함)
  - GET  /api/stock                     : '현재 재고가 있는' 상품의 수량 (재고 0인 상품은 나오지 않는다!)
  - POST /api/stock/products/{id}/consume : 재고 소비(판매 출고)
  - POST /api/stock/products/{id}/add     : 재고 추가(입고)
  - GET/POST /api/objects/{entity}       : 장소, 수량 단위 조회 / 상품 생성

주의: 이 파일은 실제 Grocy 서버가 없는 환경에서 작성되었다. 설치한 Grocy에서
`python -m storealert check` 와 `python -m storealert status` 로 반드시 확인할 것.
"""

from .http_util import ApiError
from .models import StockItem


class GrocyClient:
    def __init__(self, base_url, api_key, http):
        self.api = base_url.rstrip("/") + "/api"
        self.api_key = api_key
        self.http = http

    # --- 내부 도우미 ---
    def _headers(self):
        return {"GROCY-API-KEY": self.api_key}

    def _get(self, path):
        return self.http.request("GET", self.api + path, headers=self._headers())

    def _post(self, path, body):
        return self.http.request("POST", self.api + path, headers=self._headers(), body=body)

    # --- 연결 확인 ---
    def check_connection(self):
        """API 키와 주소가 맞는지 확인한다. 실패하면 ApiError."""
        self._get("/objects/products?limit=1")
        return True

    # --- 재고 조회 ---
    def get_inventory(self):
        """모든 활성 상품의 (이름, 현재 수량, 최소 재고량) 목록을 돌려준다.

        /stock 에는 재고 0인 상품이 없으므로, 전체 상품 목록(/objects/products)을
        기준으로 삼고 /stock 에 없는 상품은 수량 0으로 계산한다.
        """
        products = self._get("/objects/products") or []
        stock_rows = self._get("/stock") or []
        amounts = {}
        for row in stock_rows:
            pid = int(row["product_id"])
            amounts[pid] = amounts.get(pid, 0.0) + float(row.get("amount") or 0)
        items = []
        for p in products:
            if str(p.get("active", "1")) in ("0", "False", "false"):
                continue
            pid = int(p["id"])
            items.append(
                StockItem(
                    product_id=pid,
                    name=str(p.get("name", f"상품{pid}")),
                    amount=amounts.get(pid, 0.0),
                    min_stock=float(p.get("min_stock_amount") or 0),
                )
            )
        return items

    # --- 재고 변경 ---
    def consume(self, product_id, amount):
        return self._post(
            f"/stock/products/{int(product_id)}/consume",
            {"amount": amount, "transaction_type": "consume", "spoiled": False},
        )

    def add(self, product_id, amount):
        return self._post(
            f"/stock/products/{int(product_id)}/add",
            {"amount": amount, "transaction_type": "purchase"},
        )

    # --- 데모 데이터 준비용 ---
    def get_locations(self):
        return self._get("/objects/locations") or []

    def get_quantity_units(self):
        return self._get("/objects/quantity_units") or []

    def create_product(self, name, min_stock, location_id, qu_id):
        """상품을 만들고 새 상품 id를 돌려준다.

        Grocy 버전에 따라 필드 이름이 다를 수 있어, 실패하면 필수 필드만으로 한 번 더 시도한다.
        그래도 실패하면 Grocy 웹 화면에서 상품을 직접 등록하면 된다. (docs/RUNBOOK 참고)
        """
        full = {
            "name": name,
            "location_id": location_id,
            "qu_id_purchase": qu_id,
            "qu_id_stock": qu_id,
            "qu_id_consume": qu_id,
            "qu_id_price": qu_id,
            "min_stock_amount": min_stock,
        }
        try:
            res = self._post("/objects/products", full)
        except ApiError:
            minimal = {k: full[k] for k in ("name", "location_id", "qu_id_purchase", "qu_id_stock", "min_stock_amount")}
            res = self._post("/objects/products", minimal)
        return int(res["created_object_id"])
