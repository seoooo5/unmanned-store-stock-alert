# 실행 순서 (실제 Grocy / ntfy 연결)

> 이 문서의 명령은 공식 문서 내용을 바탕으로 정리했지만, 작성 환경에서는 실제 서버를 띄워 보지 못했습니다.
> 각 단계의 "확인" 항목이 통과하는지 직접 보고, 안 되면 Issue 로 기록하세요.

## 0. 준비
- Ubuntu VM, Docker, Docker Compose 플러그인, Python 3.9+, Git

## 1. Grocy 실행 (원본 재현, Level 2)
```bash
docker compose up -d grocy
```
확인: 브라우저에서 `http://localhost:9283` → 로그인 화면. 기본 계정은 이미지 문서 기준 `admin / admin`. **바로 비밀번호를 바꾼다.**

## 2. API 키 만들기
Grocy 웹 → 설정 → "API 키 관리"(`/manageapikeys`) → 키 추가 → `.env` 의 `GROCY_API_KEY` 에 붙여넣기.

## 3. 장소와 수량 단위 확인
Grocy 에 "장소(location)"와 "수량 단위"가 하나 이상 있어야 `setup-demo` 가 상품을 만들 수 있다. 없으면 웹에서 하나씩 만든다.

## 4. ntfy 실행과 구독
```bash
docker compose up -d ntfy
```
- 스마트폰 ntfy 앱 또는 브라우저(`http://localhost:8080`)에서 `.env` 의 `NTFY_TOPIC` 과 같은 이름을 구독한다.
- 스마트폰이 같은 네트워크에서 VM 에 접속할 수 있는지(VM 네트워크 설정)는 환경마다 다르다. 안 되면 브라우저 구독으로 먼저 확인한다.

## 5. 연결 확인
```bash
python3 -m storealert check
python3 -m storealert test-notify     # 구독한 화면에 알림이 와야 함
```

## 6. 데모 데이터와 시험
```bash
python3 -m storealert setup-demo      # 실패하면 Grocy 웹에서 상품 6개를 직접 등록 (이름·최소 재고량은 README 의 표)
python3 -m storealert status
```
상품 생성 API 의 필드는 Grocy 버전에 따라 다를 수 있다. 실패 메시지를 Issue 에 남기고 웹에서 직접 등록해도 된다.

## 7. 알림 시험
터미널 1: `python3 -m storealert watch --interval 10`
터미널 2: `python3 -m storealert simulate --seed 42 --interval 5 --count 30`
→ 재고가 줄다가 최소 재고량 이하가 되면 알림이 온다.
`python3 -m storealert report` 로 지연/누락 확인. 보충: `python3 -m storealert restock`

## 8. 전체를 Compose 로 (Level 3 통합)
```bash
sh scripts/make_cert.sh               # Nginx 용 자체 서명 인증서 (경고가 뜨는 것이 정상)
docker compose up -d --build
docker compose --profile sim run --rm simulator
python3 -m storealert report --sim-log data/sim_events.csv --alert-log data/alert_events.csv
```
접속: Grocy `http://localhost:9283`, Nginx 경유 `https://localhost:9443`.

## 문제 해결
| 증상 | 확인 |
|---|---|
| `check` 에서 Grocy 실패 | 주소·포트, API 키, `docker compose ps`, `docker compose logs grocy` |
| 알림이 안 옴 | 토픽 이름 일치, `test-notify` 먼저, `docker compose logs ntfy` |
| 알림이 계속 반복 | `data/alert_state.json` 이 저장되는지(권한/경로) |
| 인증서 경고 | 실습용 자체 서명이라 정상. 코드에서 https 로 접속할 때만 `VERIFY_TLS=false` |
