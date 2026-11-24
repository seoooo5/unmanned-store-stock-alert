"""HTTP 계층을 가짜로 바꿔서 Grocy/ntfy 클라이언트가 보내는 요청의 모양을 확인한다.
(실제 서버 연결 시험이 아니다. 실제 확인은 docs/RUNBOOK.md 의 'check' 단계.)"""
import unittest

from storealert.grocy_client import GrocyClient
from storealert.ntfy_client import NtfyClient


class FakeHttp:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def request(self, method, url, headers=None, body=None):
        self.calls.append((method, url, headers or {}, body))
        return self.responses.get((method, url.split("?")[0]))


class GrocyClientTest(unittest.TestCase):
    def test_inventory_includes_zero_stock_products(self):
        http = FakeHttp({
            ("GET", "http://g/api/objects/products"): [
                {"id": "1", "name": "콜라", "min_stock_amount": "5", "active": "1"},
                {"id": "2", "name": "생수", "min_stock_amount": "10", "active": "1"},
                {"id": "3", "name": "단종", "min_stock_amount": "1", "active": "0"},
            ],
            # /stock 에는 재고가 있는 상품만 나온다 (생수는 재고 0이라 없음)
            ("GET", "http://g/api/stock"): [{"product_id": "1", "amount": "3"}, {"product_id": "1", "amount": "2"}],
        })
        items = GrocyClient("http://g/", "KEY", http).get_inventory()
        by_name = {i.name: i for i in items}
        self.assertEqual(set(by_name), {"콜라", "생수"})     # 비활성 상품 제외
        self.assertEqual(by_name["콜라"].amount, 5.0)        # 여러 줄 합산
        self.assertEqual(by_name["생수"].amount, 0.0)        # 재고 0 도 포함
        self.assertEqual(by_name["생수"].level, "out")
        self.assertEqual(http.calls[0][2]["GROCY-API-KEY"], "KEY")

    def test_consume_request(self):
        http = FakeHttp({})
        GrocyClient("http://g", "K", http).consume(4, 2)
        method, url, headers, body = http.calls[0]
        self.assertEqual((method, url), ("POST", "http://g/api/stock/products/4/consume"))
        self.assertEqual(body["amount"], 2)
        self.assertEqual(body["transaction_type"], "consume")


class NtfyClientTest(unittest.TestCase):
    def test_publish_json(self):
        http = FakeHttp({})
        NtfyClient("http://n/", "mytopic", http, token="tk").publish("제목", "본문", 4, ["warning"])
        method, url, headers, body = http.calls[0]
        self.assertEqual((method, url), ("POST", "http://n"))
        self.assertEqual(headers["Authorization"], "Bearer tk")
        self.assertEqual(body["topic"], "mytopic")
        self.assertEqual(body["priority"], 4)


if __name__ == "__main__":
    unittest.main()
