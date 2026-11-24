"""명령줄 진입점.  사용법: python -m storealert <명령> [옵션]"""

import argparse
import random
import sys
import time
import unicodedata

from .alert_logic import AlertEngine, AlertState
from .config import Config
from .eventlog import ALERT_COLUMNS, SIM_COLUMNS, EventLog
from .fakes import DEMO_PRODUCTS, FakeGrocy, FakeNtfy
from .grocy_client import GrocyClient
from .http_util import ApiError, HttpClient
from .models import LEVEL_LOW, LEVEL_OK, LEVEL_OUT, fmt_num
from .ntfy_client import NtfyClient
from .report import format_report, report_from_files
from .simulator import Simulator
from .watcher import Watcher

LEVEL_LABEL = {LEVEL_OK: "정상", LEVEL_LOW: "부족", LEVEL_OUT: "품절"}


def _width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def _pad(s, w):
    return s + " " * max(0, w - _width(s))


def print_table(items):
    print(f"{_pad('ID', 4)}{_pad('상품', 14)}{_pad('현재', 8)}{_pad('최소', 8)}상태")
    print("-" * 42)
    for i in items:
        print(
            f"{_pad(str(i.product_id), 4)}{_pad(i.name, 14)}{_pad(fmt_num(i.amount), 8)}"
            f"{_pad(fmt_num(i.min_stock), 8)}{LEVEL_LABEL[i.level]}"
        )


def build_clients(cfg):
    http = HttpClient(verify_tls=cfg.verify_tls)
    grocy = GrocyClient(cfg.grocy_url, cfg.grocy_api_key, http)
    ntfy = NtfyClient(cfg.ntfy_url, cfg.ntfy_topic, http, cfg.ntfy_token)
    return grocy, ntfy


# ---------------- 명령 구현 ----------------

def cmd_check(args, cfg):
    grocy, ntfy = build_clients(cfg)
    ok = True
    try:
        grocy.check_connection()
        print(f"[OK] Grocy 연결 성공: {cfg.grocy_url}")
    except ApiError as e:
        ok = False
        print(f"[실패] Grocy: {e}\n  -> GROCY_URL, GROCY_API_KEY 를 확인하세요.")
    try:
        ntfy.health()
        print(f"[OK] ntfy 서버 응답: {cfg.ntfy_url}")
    except ApiError as e:
        ok = False
        print(f"[실패] ntfy: {e}\n  -> NTFY_URL 을 확인하거나 'test-notify' 로 직접 전송해 보세요.")
    return 0 if ok else 1


def cmd_test_notify(args, cfg):
    _, ntfy = build_clients(cfg)
    ntfy.publish("테스트 알림", "무인 매장 재고 알림 시스템 테스트입니다.", priority=3, tags=["white_check_mark"])
    print(f"전송했습니다. 토픽 '{cfg.ntfy_topic}' 를 구독 중인 기기를 확인하세요.")
    return 0


def cmd_status(args, cfg):
    grocy, _ = build_clients(cfg)
    print_table(grocy.get_inventory())
    return 0


def cmd_setup_demo(args, cfg):
    grocy, _ = build_clients(cfg)
    locations = grocy.get_locations()
    units = grocy.get_quantity_units()
    if not locations or not units:
        print("Grocy에 '장소' 또는 '수량 단위'가 없습니다. Grocy 웹 화면에서 먼저 하나씩 만드세요.")
        return 1
    loc_id, qu_id = int(locations[0]["id"]), int(units[0]["id"])
    existing = {i.name for i in grocy.get_inventory()}
    for name, min_stock, start in DEMO_PRODUCTS:
        if name in existing:
            print(f"- {name}: 이미 있음 (건너뜀)")
            continue
        pid = grocy.create_product(name, min_stock, loc_id, qu_id)
        grocy.add(pid, start)
        print(f"+ {name}: 만듦 (id={pid}, 최소 {min_stock}, 처음 재고 {start})")
    print_table(grocy.get_inventory())
    return 0


def cmd_simulate(args, cfg):
    grocy, _ = build_clients(cfg)
    rng = random.Random(args.seed)
    sim = Simulator(grocy, rng, cfg.sim_max_quantity, EventLog(cfg.sim_log, SIM_COLUMNS))
    interval = args.interval if args.interval is not None else cfg.sim_interval_sec
    n = 0
    print(f"시뮬레이터 시작 (seed={args.seed}, 간격 {interval}초, 중지: Ctrl+C)")
    try:
        while args.count == 0 or n < args.count:
            ev = sim.step()
            if ev is None:
                print("모든 상품의 재고가 0입니다. 'restock' 으로 보충하세요.")
                break
            n += 1
            print(f"[판매 {n}] {ev['item'].name} -{ev['quantity']} (남은 재고 {fmt_num(ev['after'])})")
            if args.count == 0 or n < args.count:
                time.sleep(interval)
    except KeyboardInterrupt:
        print("\n중지했습니다.")
    return 0


def cmd_restock(args, cfg):
    grocy, _ = build_clients(cfg)
    sim = Simulator(grocy, random.Random(0), cfg.sim_max_quantity, EventLog(cfg.sim_log, SIM_COLUMNS))
    done = sim.restock(args.amount)
    for item, add in done:
        print(f"+ {item.name}: {fmt_num(add)}개 입고")
    if not done:
        print("보충할 상품이 없습니다.")
    return 0


def cmd_watch(args, cfg):
    grocy, ntfy = build_clients(cfg)
    engine = AlertEngine(AlertState(cfg.state_file), cfg.remind_after_sec)
    watcher = Watcher(grocy, ntfy, engine, EventLog(cfg.alert_log, ALERT_COLUMNS))
    interval = args.interval if args.interval is not None else cfg.poll_interval_sec
    print(f"감시 시작: {interval}초마다 Grocy를 조회합니다. (중지: Ctrl+C)")
    try:
        while True:
            try:
                items, alerts = watcher.poll_once()
                stamp = time.strftime("%H:%M:%S")
                low = sum(1 for i in items if i.level != LEVEL_OK)
                print(f"[{stamp}] 조회 완료: 상품 {len(items)}개, 부족/품절 {low}개, 이번에 보낸 알림 {len(alerts)}건")
            except ApiError as e:
                print(f"[오류] {e}  (다음 주기에 다시 시도)")
                if args.once:
                    return 1
            if args.once:
                return 0
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n중지했습니다.")
    return 0


def cmd_report(args, cfg):
    summary, crossings = report_from_files(args.sim_log or cfg.sim_log, args.alert_log or cfg.alert_log)
    print(format_report(summary, crossings))
    return 0


def cmd_demo(args, cfg):
    """Grocy/ntfy 없이 메모리 안에서 전체 흐름을 보여 준다. 시간은 '가상 시간'이다."""
    start = 1_700_000_000.0
    clock_t = [start]

    def clock():
        return clock_t[0]

    grocy, ntfy = FakeGrocy(), FakeNtfy(echo=True)
    sim_log = EventLog("logs/demo_sim_events.csv", SIM_COLUMNS)
    alert_log = EventLog("logs/demo_alert_events.csv", ALERT_COLUMNS)
    for p in (sim_log.path, alert_log.path):
        if p.exists():
            p.unlink()
    sim = Simulator(grocy, random.Random(args.seed), cfg.sim_max_quantity, sim_log, clock)
    engine = AlertEngine(AlertState(None), 0)
    watcher = Watcher(grocy, ntfy, engine, alert_log, clock)
    sale_every, poll_every = 10.0, args.poll_every
    print(f"[데모] 가상 시간: 판매 {sale_every:.0f}초마다 1건, 재고 조회 {poll_every:.0f}초마다 (seed={args.seed})")
    print_table(grocy.get_inventory())
    next_poll = poll_every
    for step in range(1, args.steps + 1):
        clock_t[0] += sale_every
        ev = sim.step()
        if ev:
            print(f"[{step}] 판매: {ev['item'].name} -{ev['quantity']} -> 남은 {fmt_num(ev['after'])}")
        if clock_t[0] - start >= next_poll:  # 조회 시각이 되면 (판매 시각 직후) 재고를 조회한다
            watcher.poll_once()
            while next_poll <= clock_t[0] - start:
                next_poll += poll_every
        if args.restock_every and step % args.restock_every == 0:
            clock_t[0] += 1
            done = sim.restock()
            print(f"[{step}] 점주가 보충함: " + ", ".join(f"{i.name}+{fmt_num(a)}" for i, a in done))
    clock_t[0] += poll_every  # 마지막 판매 뒤 한 번 더 조회해, 아직 조회되지 않은 건을 정리한다
    watcher.poll_once()
    print("\n[데모 종료] 최종 재고")
    print_table(grocy.get_inventory())
    summary, crossings = report_from_files(sim_log.path, alert_log.path)
    print()
    print(format_report(summary, crossings))
    print("\n(위 지연 시간은 '가상 시간' 기준입니다. 실제 측정은 Grocy+ntfy 환경에서 하세요.)")
    return 0


# ---------------- 인자 파서 ----------------

def build_parser():
    p = argparse.ArgumentParser(prog="storealert", description="무인 매장 재고 부족 알림 시스템")
    p.add_argument("--env", default=".env", help=".env 파일 경로 (기본: .env)")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("check", help="Grocy와 ntfy 연결 확인").set_defaults(func=cmd_check)
    sub.add_parser("test-notify", help="ntfy로 테스트 알림 1건 전송").set_defaults(func=cmd_test_notify)
    sub.add_parser("status", help="현재 재고 표 보기").set_defaults(func=cmd_status)
    sub.add_parser("setup-demo", help="Grocy에 데모 상품과 처음 재고 등록").set_defaults(func=cmd_setup_demo)

    s = sub.add_parser("simulate", help="랜덤 판매로 재고 줄이기")
    s.add_argument("--count", type=int, default=0, help="판매 횟수 (0이면 계속)")
    s.add_argument("--interval", type=float, default=None, help="판매 간격(초)")
    s.add_argument("--seed", type=int, default=None, help="난수 seed (같은 값이면 같은 순서로 재현)")
    s.set_defaults(func=cmd_simulate)

    r = sub.add_parser("restock", help="부족/품절 상품 보충")
    r.add_argument("--amount", type=float, default=None, help="상품마다 넣을 수량 (생략하면 최소 재고량의 2배까지)")
    r.set_defaults(func=cmd_restock)

    w = sub.add_parser("watch", help="주기적으로 재고를 조회하고 알림 전송")
    w.add_argument("--once", action="store_true", help="한 번만 조회하고 끝내기")
    w.add_argument("--interval", type=float, default=None, help="조회 간격(초)")
    w.set_defaults(func=cmd_watch)

    rp = sub.add_parser("report", help="알림 지연 시간과 누락 건수 계산")
    rp.add_argument("--sim-log", default=None)
    rp.add_argument("--alert-log", default=None)
    rp.set_defaults(func=cmd_report)

    d = sub.add_parser("demo", help="Grocy/ntfy 없이 전체 흐름 데모 (가상 시간)")
    d.add_argument("--steps", type=int, default=60)
    d.add_argument("--seed", type=int, default=1)
    d.add_argument("--poll-every", type=float, default=60.0, help="가상 조회 간격(초)")
    d.add_argument("--restock-every", type=int, default=40, help="n번째 판매마다 보충 (0이면 안 함)")
    d.set_defaults(func=cmd_demo)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    cfg = Config.load(args.env)
    try:
        return args.func(args, cfg)
    except ApiError as e:
        print(f"[오류] {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
