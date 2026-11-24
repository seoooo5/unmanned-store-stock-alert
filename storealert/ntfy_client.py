"""ntfy 푸시 알림 클라이언트.

ntfy는 서버 주소에 JSON을 POST 하면 알림을 보낸다.
  {"topic": "...", "title": "...", "message": "...", "priority": 3, "tags": ["warning"]}
JSON 방식을 쓰면 한글 제목도 HTTP 헤더 문제 없이 보낼 수 있다.
(토픽 이름은 사실상 비밀번호 역할을 하므로 추측하기 어려운 이름을 쓰는 것이 좋다.)
"""


class NtfyClient:
    def __init__(self, base_url, topic, http, token=""):
        self.base_url = base_url.rstrip("/")
        self.topic = topic
        self.http = http
        self.token = token

    def health(self):
        return self.http.request("GET", self.base_url + "/v1/health")

    def publish(self, title, message, priority=3, tags=None):
        headers = {}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        body = {
            "topic": self.topic,
            "title": title,
            "message": message,
            "priority": priority,
            "tags": list(tags or []),
        }
        return self.http.request("POST", self.base_url, headers=headers, body=body)
