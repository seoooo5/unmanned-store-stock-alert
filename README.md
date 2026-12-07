# 무인 매장 재고 부족 알림 시스템

오픈소스 **Grocy**(재고 관리)와 **ntfy**(푸시 알림)를 연결하고, 팀이 만든 **Python 알림 모듈**과
**랜덤 판매 시뮬레이터**로 "재고가 최소 재고량 이하로 떨어지면 점주 스마트폰에 알림"을 보내는 프로젝트입니다.
(오픈소스 기초설계 팀 프로젝트, 5조)

> **상태**: 자동 테스트와 `demo` 명령에 더해, 팀원 VM에서 실제 Grocy·ntfy·Nginx 에 연결해 동작을 확인했습니다
> (확인 순서와 화면은 `docs/REPRODUCTION.md`). 설치 순서는 `docs/RUNBOOK.md` 를 따르세요.
> 결과는 **시뮬레이션(랜덤 판매) 기반**이며 실제 매장의 효과를 뜻하지 않습니다.

## 어떻게 동작하나

```
[랜덤 판매 시뮬레이터] --재고 소비(consume)--> [Grocy] <--주기적 조회(REST API)-- [알림 모듈]
                                                                                       |
                                                              최소 재고량 이하 판별 → [ntfy] → 점주 스마트폰
```

- 바코드 스캔은 구현하지 않습니다. 대신 시뮬레이터가 무작위 상품·수량으로 판매를 흉내 내어 Grocy 재고를 줄입니다.
- 알림 모듈은 `POLL_INTERVAL_SEC`(기본값: 30초) 마다 Grocy를 조회합니다. **엄밀한 실시간이 아니라 주기적 조회**이므로,
  알림 지연은 최대 조회 간격만큼 생길 수 있습니다.

## 1분 체험 (서버 설치 없이)

파이썬 3.9 이상만 있으면 됩니다. 외부 라이브러리는 필요 없습니다.

```bash
python3 -m storealert demo
python3 -m unittest discover -s tests -v
```

- 첫 줄: 가상 시간으로 전체 흐름 보기
- 둘째 줄: 자동 테스트 22개

## 실제 환경에서 실행

새 Ubuntu VM이라면 `docs/RUNBOOK.md` 의 **0. 준비**(Git, Docker Engine 설치, 저장소 받기, .env 만들기)부터 따르세요.
Docker Desktop 이 아니라 **Docker Engine** 을 설치합니다. 명령은 한 줄에 하나씩 입력합니다.

요약:

```bash
cp .env.example .env
docker compose up -d grocy ntfy
python3 -m storealert check
python3 -m storealert setup-demo
python3 -m storealert watch --interval 10
python3 -m storealert simulate --seed 42
python3 -m storealert report
```

1. `.env` 를 만들고 `NTFY_TOPIC` 을 추측하기 어려운 이름으로 바꿉니다.
2. Grocy, ntfy 를 먼저 실행합니다.
3. Grocy 웹(`http://localhost:9283`)에서 비밀번호를 바꾸고, `/manageapikeys` 에서 API 키를 발급해 `.env` 의 `GROCY_API_KEY` 에 넣습니다.
4. `check` 로 연결을 확인하고, `setup-demo` 로 데모 상품 6개를 등록합니다.
5. 터미널 1에서 `watch`, 터미널 2에서 `simulate` 를 실행하고, 끝나면 `report` 로 알림 지연·누락을 계산합니다.

## 데모 상품

`setup-demo` 가 등록하는 상품입니다. 실패하면 Grocy 웹에서 이 표대로 직접 등록합니다.

| 상품 | 최소 재고량 | 처음 재고 |
|---|---|---|
| 콜라 | 5 | 12 |
| 생수 | 10 | 20 |
| 과자 | 5 | 10 |
| 라면 | 6 | 12 |
| 아이스크림 | 8 | 16 |
| 캔커피 | 4 | 8 |

## 명령어

| 명령 | 설명 |
|---|---|
| `check` | Grocy / ntfy 연결 확인 |
| `test-notify` | ntfy 로 테스트 알림 1건 |
| `status` | 현재 재고 표 |
| `setup-demo` | 데모 상품 6개를 Grocy 에 등록 |
| `simulate [--count N] [--interval 초] [--seed 값]` | 랜덤 판매. seed 가 같으면 같은 순서 |
| `restock [--amount N]` | 부족/품절 상품 보충 |
| `watch [--once] [--interval 초]` | 주기적 조회 + 알림 |
| `report [--sim-log 파일] [--alert-log 파일]` | 알림 지연 시간, 누락 건수 계산 |
| `demo` | 서버 없이 전체 흐름 보기 |

## 알림 규칙

1. 재고가 최소 재고량 **이하**가 되면 알림 (최소 재고량이 0이면 대상 아님)
2. 부족 → 품절(0)이 되면 한 번 더 알림
3. 같은 상태가 계속되면 반복하지 않음 (`REMIND_AFTER_SEC` 로 재알림 가능)
4. 재고가 다시 최소 재고량을 넘으면 기록을 지움
5. ntfy 전송 실패 시 "알렸다"고 기록하지 않아 다음 조회에서 재시도

## 원본과 달라진 점 (팀 개선 기능)

- **권장 보충량 표시**: 재고 부족 알림 끝에 '권장 보충 N개'를 함께 보냅니다.
  - 계산: 최소 재고량의 2배에서 현재 재고를 뺀 값 (0보다 작으면 0)
  - 구현: `storealert/alert_logic.py` 의 `build_message`, 테스트: `tests/` 에 추가
- 원본 Grocy 는 재고 부족을 웹 화면에 표시합니다(`docs/REPRODUCTION.md` B-4). 이 프로젝트는 여기에 ntfy 푸시 알림과 권장 보충량을 더했습니다.

## 구성 요소와 라이선스

라이선스는 각 프로젝트의 GitHub 저장소에서 2026-12-01에 직접 확인했습니다.

| 구성 | 역할 | 라이선스 | 확인한 곳 |
|---|---|---|---|
| [Grocy](https://github.com/grocy/grocy) | 재고 관리, REST API | MIT | GitHub 저장소 LICENSE (2026-12-01) |
| [ntfy](https://github.com/binwiederhier/ntfy) | 푸시 알림 | Apache 2.0 / GPLv2 이중 라이선스 | GitHub 저장소 LICENSE, README (2026-12-01) |
| [Nginx](https://github.com/nginx/nginx) | HTTPS 리버스 프록시 | BSD-2-Clause | GitHub 저장소 LICENSE (2026-12-01) |
| [Docker Compose](https://github.com/docker/compose) | 통합 실행 | Apache 2.0 | GitHub 저장소 LICENSE (2026-12-01) |
| `storealert/` (이 저장소) | 알림 모듈, 시뮬레이터, 검증 도구 | MIT | 이 저장소 LICENSE |

Grocy는 LinuxServer.io가 만든 Docker 이미지(`lscr.io/linuxserver/grocy`)로 실행합니다. 이 이미지를 만드는 저장소([linuxserver/docker-grocy](https://github.com/linuxserver/docker-grocy))는 GPL-3.0이고, 이미지 안의 Grocy 자체는 MIT입니다.

## AI 활용 내역

이 저장소의 초기 코드와 문서 초안은 AI(LLM)의 도움을 받아 작성했습니다. 팀원은 코드를 직접 읽고 실행·수정하며,
수정 내역은 Git 커밋과 Pull Request로 남깁니다. 실행과 검증 결과는 팀이 직접 확인한 것만 문서에 기록합니다.

## 폴더

```
storealert/   파이썬 패키지 (config, grocy_client, ntfy_client, alert_logic, simulator, watcher, report, cli)
tests/        자동 테스트
docs/         RUNBOOK(실행 순서), REPRODUCTION(재현 기록), DECISIONS(팀 결정), ENV(VM 환경),
              VERIFICATION(검증 방법), PROPOSAL_CHANGES(제안서와 달라진 점), img/(스크린샷)
nginx/        Nginx 설정        scripts/  인증서 생성 스크립트
```
