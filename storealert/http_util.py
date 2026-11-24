"""표준 라이브러리(urllib)만 쓰는 아주 작은 HTTP 도우미."""

import json
import ssl
import urllib.error
import urllib.request


class ApiError(Exception):
    """HTTP 요청이 실패했을 때 발생한다."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class HttpClient:
    def __init__(self, verify_tls=True, timeout=10.0):
        self.timeout = timeout
        self._ctx = None
        if not verify_tls:
            # 자체 서명 인증서(Nginx 실습용)를 쓸 때만 검증을 끈다.
            self._ctx = ssl.create_default_context()
            self._ctx.check_hostname = False
            self._ctx.verify_mode = ssl.CERT_NONE

    def request(self, method, url, headers=None, body=None):
        """JSON 요청을 보내고 응답을 파싱해서 돌려준다 (본문이 없으면 None)."""
        data = None
        hdrs = {"Accept": "application/json"}
        hdrs.update(headers or {})
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout, context=self._ctx) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="replace")[:300]
            raise ApiError(f"{method} {url} -> HTTP {e.code}: {detail}", status=e.code) from e
        except (urllib.error.URLError, OSError) as e:
            raise ApiError(f"{method} {url} 연결 실패: {e}") from e
        if not raw:
            return None
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            return raw.decode("utf-8", errors="replace")
