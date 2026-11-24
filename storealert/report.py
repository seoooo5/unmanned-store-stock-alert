"""검증 지표 계산: 알림 지연 시간과 알림 누락 건수.

정의
 - 하락 사건(crossing): 판매로 재고가 '최소 재고량 초과'에서 '이하'로 처음 떨어진 순간
 - 알림 지연: 하락 사건 시각 ~ 그 상품의 첫 알림 시각
 - 누락: 하락 사건 뒤, 같은 상품이 최소 재고량을 다시 넘기 전에 알림이 한 번도 없는 경우
"""

from .eventlog import read_rows


def _f(x):
    return float(x)


def compute_report(sim_rows, alert_rows):
    events_by_pid = {}
    for r in sim_rows:
        events_by_pid.setdefault(r["product_id"], []).append(r)
    alerts_by_pid = {}
    for r in alert_rows:
        alerts_by_pid.setdefault(r["product_id"], []).append(r)

    crossings = []
    for pid, events in events_by_pid.items():
        events.sort(key=lambda r: _f(r["epoch"]))
        for idx, e in enumerate(events):
            mn = _f(e["min_stock"])
            if e["event"] != "consume" or mn <= 0:
                continue
            if not (_f(e["before"]) > mn and _f(e["after"]) <= mn):
                continue
            t0 = _f(e["epoch"])
            # 이 상품이 다시 최소 재고량을 넘는 다음 사건(보충)의 시각
            t_recover = float("inf")
            for later in events[idx + 1:]:
                if _f(later["after"]) > mn:
                    t_recover = _f(later["epoch"])
                    break
            hits = [
                a for a in alerts_by_pid.get(pid, [])
                if t0 <= _f(a["epoch"]) < t_recover
            ]
            delay = None
            if hits:
                delay = min(_f(a["epoch"]) for a in hits) - t0
            crossings.append({"product_id": pid, "name": e["name"], "time": e["time"], "delay": delay})

    delays = [c["delay"] for c in crossings if c["delay"] is not None]
    summary = {
        "crossings": len(crossings),
        "notified": len(delays),
        "missed": len(crossings) - len(delays),
        "delay_avg": sum(delays) / len(delays) if delays else None,
        "delay_min": min(delays) if delays else None,
        "delay_max": max(delays) if delays else None,
    }
    return summary, crossings


def format_report(summary, crossings):
    lines = ["=== 검증 결과 (알림 지연 / 누락) ==="]
    for c in crossings:
        d = "누락" if c["delay"] is None else f"{c['delay']:.1f}초"
        lines.append(f"  {c['time']}  {c['name']:<8} 지연: {d}")
    lines.append("-" * 40)
    lines.append(f"재고 부족으로 떨어진 건수 : {summary['crossings']}")
    lines.append(f"알림이 간 건수           : {summary['notified']}")
    lines.append(f"누락 건수                : {summary['missed']}")
    if summary["delay_avg"] is not None:
        lines.append(
            f"알림 지연(초) 평균/최소/최대 : {summary['delay_avg']:.1f} / "
            f"{summary['delay_min']:.1f} / {summary['delay_max']:.1f}"
        )
    return "\n".join(lines)


def report_from_files(sim_log, alert_log):
    return compute_report(read_rows(sim_log), read_rows(alert_log))
