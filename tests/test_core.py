import random
import tempfile
import unittest
from pathlib import Path

from storealert.alert_logic import AlertEngine, AlertState, build_message
from storealert.config import Config, load_dotenv
from storealert.eventlog import ALERT_COLUMNS, SIM_COLUMNS, EventLog
from storealert.fakes import FakeGrocy, FakeNtfy
from storealert.http_util import ApiError
from storealert.models import LEVEL_LOW, LEVEL_OK, LEVEL_OUT, StockItem
from storealert.report import compute_report
from storealert.simulator import Simulator
from storealert.watcher import Watcher


class LevelTest(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(StockItem(1, "a", 6, 5).level, LEVEL_OK)
        self.assertEqual(StockItem(1, "a", 5, 5).level, LEVEL_LOW)   # '이하'
        self.assertEqual(StockItem(1, "a", 1, 5).level, LEVEL_LOW)
        self.assertEqual(StockItem(1, "a", 0, 5).level, LEVEL_OUT)
        self.assertEqual(StockItem(1, "a", 0, 0).level, LEVEL_OK)    # 최소 재고량 미설정


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.engine = AlertEngine(AlertState(None), remind_after_sec=0)

    def test_new_alert_then_silence(self):
        low = [StockItem(1, "콜라", 3, 5)]
        a = self.engine.evaluate(low, 100)
        self.assertEqual(len(a), 1)
        self.engine.commit(a, 100)
        self.assertEqual(self.engine.evaluate(low, 160), [])        # 반복 알림 없음

    def test_worse_alert(self):
        a = self.engine.evaluate([StockItem(1, "콜라", 3, 5)], 100)
        self.engine.commit(a, 100)
        b = self.engine.evaluate([StockItem(1, "콜라", 0, 5)], 160)
        self.assertEqual([x.reason for x in b], ["worse"])

    def test_recovery_then_new_alert(self):
        a = self.engine.evaluate([StockItem(1, "콜라", 3, 5)], 100)
        self.engine.commit(a, 100)
        self.assertEqual(self.engine.evaluate([StockItem(1, "콜라", 10, 5)], 200), [])
        self.assertIsNone(self.engine.state.get(1))
        c = self.engine.evaluate([StockItem(1, "콜라", 2, 5)], 300)
        self.assertEqual(len(c), 1)

    def test_partial_restock_silent(self):
        a = self.engine.evaluate([StockItem(1, "콜라", 0, 5)], 100)
        self.engine.commit(a, 100)
        self.assertEqual(self.engine.evaluate([StockItem(1, "콜라", 2, 5)], 160), [])
        self.assertEqual(self.engine.state.get(1)["level"], LEVEL_LOW)

    def test_remind(self):
        eng = AlertEngine(AlertState(None), remind_after_sec=300)
        it = [StockItem(1, "콜라", 3, 5)]
        eng.commit(eng.evaluate(it, 0), 0)
        self.assertEqual(eng.evaluate(it, 299), [])
        self.assertEqual([x.reason for x in eng.evaluate(it, 300)], ["remind"])

    def test_state_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "s.json"
            st = AlertState(path)
            eng = AlertEngine(st)
            eng.commit(eng.evaluate([StockItem(7, "x", 1, 5)], 10), 10)
            self.assertEqual(AlertState(path).get(7)["level"], LEVEL_LOW)

    def test_message(self):
        alerts = self.engine.evaluate([StockItem(1, "콜라", 0, 5), StockItem(2, "생수", 4, 10)], 0)
        title, body, prio, tags = build_message(alerts)
        self.assertIn("2건", title)
        self.assertIn("[품절] 콜라: 0개 (최소 5개)", body)
        self.assertIn("[부족] 생수: 4개 (최소 10개)", body)
        self.assertEqual(prio, 4)

    def test_message_includes_restock_hint(self):
        # 콜라 3개, 최소 5개 -> 최소*2 - 현재 = 7
        alerts = self.engine.evaluate([StockItem(1, "콜라", 3, 5)], 0)
        title, body, prio, tags = build_message(alerts)
        self.assertIn("권장 보충 7개", body)

    def test_restock_hint_when_sold_out(self):
        # 콜라 0개(품절), 최소 5개 -> 5*2 - 0 = 10
        alerts = self.engine.evaluate([StockItem(1, "콜라", 0, 5)], 0)
        title, body, prio, tags = build_message(alerts)
        self.assertIn("권장 보충 10개", body)


class WatcherTest(unittest.TestCase):
    def make(self, ntfy):
        grocy = FakeGrocy([("콜라", 5, 6)])
        t = [1000.0]
        w = Watcher(grocy, ntfy, AlertEngine(AlertState(None)), None, clock=lambda: t[0])
        return grocy, w

    def test_sends_once(self):
        ntfy = FakeNtfy(echo=False)
        grocy, w = self.make(ntfy)
        w.poll_once()
        self.assertEqual(len(ntfy.messages), 0)
        grocy.consume(1, 2)
        w.poll_once(); w.poll_once()
        self.assertEqual(len(ntfy.messages), 1)

    def test_failed_send_is_retried(self):
        ntfy = FakeNtfy(echo=False, fail_times=1)
        grocy, w = self.make(ntfy)
        grocy.consume(1, 3)
        with self.assertRaises(ApiError):
            w.poll_once()
        w.poll_once()                       # 다음 주기에 재시도되어야 한다
        self.assertEqual(len(ntfy.messages), 1)


class SimulatorTest(unittest.TestCase):
    def test_reproducible(self):
        def run(seed):
            g = FakeGrocy()
            s = Simulator(g, random.Random(seed), 3)
            for _ in range(20):
                s.step()
            return [(i.name, i.amount) for i in g.get_inventory()]
        self.assertEqual(run(5), run(5))
        self.assertNotEqual(run(5), run(6))

    def test_never_negative(self):
        g = FakeGrocy([("a", 1, 3)])
        s = Simulator(g, random.Random(0), 5)
        for _ in range(10):
            s.step()
        self.assertEqual(g.get_inventory()[0].amount, 0)
        self.assertIsNone(s.step())

    def test_restock(self):
        g = FakeGrocy([("a", 5, 2)])
        s = Simulator(g, random.Random(0), 3)
        s.restock()
        self.assertEqual(g.get_inventory()[0].amount, 10)


class ReportTest(unittest.TestCase):
    def sim(self, epoch, before, after, mn=5, pid="1"):
        return {"epoch": str(epoch), "event": "consume", "product_id": pid, "name": "콜라",
                "before": str(before), "after": str(after), "min_stock": str(mn), "time": "t"}

    def alert(self, epoch, pid="1"):
        return {"epoch": str(epoch), "product_id": pid}

    def test_delay_and_missed(self):
        sims = [self.sim(100, 8, 4), self.sim(500, 8, 3, pid="2")]
        alerts = [self.alert(130)]
        s, c = compute_report(sims, alerts)
        self.assertEqual(s["crossings"], 2)
        self.assertEqual(s["notified"], 1)
        self.assertEqual(s["missed"], 1)
        self.assertAlmostEqual(s["delay_avg"], 30.0)

    def test_no_crossing_when_already_low(self):
        s, _ = compute_report([self.sim(100, 4, 3)], [])
        self.assertEqual(s["crossings"], 0)


class ConfigTest(unittest.TestCase):
    def test_env_overrides_dotenv(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".env"
            p.write_text("# c\nGROCY_URL='http://a:1/'\nPOLL_INTERVAL_SEC=30\nVERIFY_TLS=false\n", encoding="utf-8")
            cfg = Config.load(str(p), environ={"POLL_INTERVAL_SEC": "5"})
            self.assertEqual(cfg.grocy_url, "http://a:1")
            self.assertEqual(cfg.poll_interval_sec, 5.0)
            self.assertFalse(cfg.verify_tls)
        self.assertEqual(load_dotenv("/no/such/file"), {})


class EventLogTest(unittest.TestCase):
    def test_header_once(self):
        with tempfile.TemporaryDirectory() as d:
            log = EventLog(Path(d) / "a.csv", ALERT_COLUMNS)
            log.append(name="x"); log.append(name="y")
            lines = (Path(d) / "a.csv").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 3)


if __name__ == "__main__":
    unittest.main()
