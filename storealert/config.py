"""설정 읽기.

우선순위: 환경 변수 > .env 파일 > 기본값.
.env 파일은 'KEY=VALUE' 형식의 단순 텍스트다. (외부 라이브러리를 쓰지 않는다.)
"""

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path=".env"):
    """.env 파일을 읽어 dict로 돌려준다. 파일이 없으면 빈 dict."""
    result = {}
    p = Path(path)
    if not p.is_file():
        return result
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        result[key.strip()] = value
    return result


def _to_bool(text, default):
    if text is None or text == "":
        return default
    return text.strip().lower() in ("1", "true", "yes", "y", "on")


@dataclass
class Config:
    grocy_url: str = "http://localhost:9283"
    grocy_api_key: str = ""
    ntfy_url: str = "http://localhost:8080"
    ntfy_topic: str = "store-stock-alert"
    ntfy_token: str = ""
    poll_interval_sec: float = 60.0
    remind_after_sec: float = 0.0  # 0이면 같은 상태에서는 다시 알리지 않는다
    sim_interval_sec: float = 10.0
    sim_max_quantity: int = 3
    verify_tls: bool = True
    state_file: str = "data/alert_state.json"
    sim_log: str = "logs/sim_events.csv"
    alert_log: str = "logs/alert_events.csv"

    @classmethod
    def load(cls, env_path=".env", environ=None):
        env = dict(load_dotenv(env_path))
        env.update(os.environ if environ is None else environ)
        d = cls()
        return cls(
            grocy_url=env.get("GROCY_URL", d.grocy_url).rstrip("/"),
            grocy_api_key=env.get("GROCY_API_KEY", d.grocy_api_key),
            ntfy_url=env.get("NTFY_URL", d.ntfy_url).rstrip("/"),
            ntfy_topic=env.get("NTFY_TOPIC", d.ntfy_topic),
            ntfy_token=env.get("NTFY_TOKEN", d.ntfy_token),
            poll_interval_sec=float(env.get("POLL_INTERVAL_SEC", d.poll_interval_sec)),
            remind_after_sec=float(env.get("REMIND_AFTER_SEC", d.remind_after_sec)),
            sim_interval_sec=float(env.get("SIM_INTERVAL_SEC", d.sim_interval_sec)),
            sim_max_quantity=int(env.get("SIM_MAX_QUANTITY", d.sim_max_quantity)),
            verify_tls=_to_bool(env.get("VERIFY_TLS"), d.verify_tls),
            state_file=env.get("STATE_FILE", d.state_file),
            sim_log=env.get("SIM_LOG", d.sim_log),
            alert_log=env.get("ALERT_LOG", d.alert_log),
        )
