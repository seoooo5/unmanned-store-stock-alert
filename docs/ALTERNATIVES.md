# 오픈소스 대안 비교 (ALTERNATIVES)

작성: 서혁준 / 확인일: 2026-12-01

최근 갱신일은 각 프로젝트의 최신 릴리스 날짜다. 직접 확인하지 못한 항목은 '확인 못함'으로 적었다.

## 1. 재고 관리

| 이름 | 라이선스 | 최근 갱신 | 설치 방법 | API | 특징 |
|---|---|---|---|---|---|
| **Grocy** (사용) | MIT | v4.7.1 (원본 릴리스 날짜 확인 못함. Docker 이미지 linuxserver/grocy의 v4.7.1 빌드 2026-10-21) | Docker 이미지(linuxserver/grocy), 또는 PHP 웹서버에 릴리스 압축 해제 | REST API. 웹 화면 기능을 모두 API로 쓸 수 있고 `/api`에 Swagger 문서 제공 | PHP + SQLite. 가정용 식료품·생활용품 관리용. 최소 재고량 설정 기능 내장 |
| InvenTree | MIT | 1.6.0 (2026-10-18, releasealert.dev 기준) | Docker, 설치 스크립트(`get.inventree.org`), 직접 설치 | REST API | Python/Django. 부품 추적과 세밀한 재고 관리 중심 |
| Homebox | AGPL-3.0 | v0.27.1 (2026-10-17, releasealert.dev 기준) | Docker 이미지(ghcr.io/sysadminsmedia/homebox), 바이너리 | REST API (Swagger 문서) | Go + SQLite. 가정 물품의 위치·보증 정보 정리 중심. 원래 저장소(hay-kot)는 보관 처리되어 sysadminsmedia가 이어서 개발 |

## 2. 푸시 알림

| 이름 | 라이선스 | 최근 갱신 | 설치 방법 | API | 특징 |
|---|---|---|---|---|---|
| **ntfy** (사용) | Apache 2.0 / GPLv2 (이중 라이선스) | v2.28.0 (2026-08-27) | Docker 이미지(binwiederhier/ntfy), 바이너리 | HTTP PUT/POST로 토픽에 메시지 전송 | Android·iOS 공식 앱 있음. 공개 서버 ntfy.sh도 있고 직접 설치도 가능 |
| Gotify | MIT | v3.1.1 (2026-09-15) | Docker 이미지(gotify/server), 바이너리 | REST API로 전송, WebSocket으로 수신 | 앱 토큰을 먼저 만들어야 전송 가능. 공식 모바일 앱은 Android만 확인됨 (iOS 앱은 확인 못함) |
| Apprise | BSD-2-Clause | v2.0.1 (2026-10-03) | Python 패키지(CLI·라이브러리), Docker 이미지(caronc/apprise, Apprise API) | 별도 프로젝트 apprise-api가 HTTP API 제공 | 자체 푸시 서버가 아니라 Telegram, Discord, ntfy 등 다른 서비스로 알림을 전달하는 도구 |

## 3. 선택 이유

- **Grocy**: MIT 라이선스이고 Docker 이미지 하나로 실행된다. 웹 화면의 기능을 모두 REST API로 쓸 수 있고 최소 재고량 기능이 내장되어 있어, 알림 모듈이 재고와 최소 재고량을 그대로 조회해 비교할 수 있다. InvenTree도 MIT와 REST API를 갖췄지만 부품 추적 중심이라 소규모 매장에는 기능이 많고, Homebox는 물품 위치·보증 정리 중심이며 AGPL-3.0이다.
- **ntfy**: 토픽 주소에 HTTP 요청 한 번만 보내면 알림이 가서 Python 모듈에 연결하기 쉽고, Android와 iOS 앱이 모두 있다. Gotify는 비슷한 기능을 갖췄지만 앱 토큰을 먼저 만들어야 하고 공식 모바일 앱은 Android만 확인됐다. Apprise는 다른 서비스로 전달하는 도구라서 알림을 받을 서비스가 따로 필요하다.

## 4. 출처

| 대상 | 확인한 곳 | 확인일 |
|---|---|---|
| Grocy | https://github.com/grocy/grocy | 2026-12-01 |
| Grocy (Docker 이미지 릴리스) | https://github.com/linuxserver/docker-grocy/releases | 2026-12-01 |
| InvenTree | https://github.com/inventree/InvenTree | 2026-12-01 |
| InvenTree (최신 릴리스) | https://releasealert.dev/github/inventree/InvenTree | 2026-12-01 |
| Homebox | https://github.com/sysadminsmedia/homebox | 2026-12-01 |
| Homebox (최신 릴리스) | https://releasealert.dev/github/sysadminsmedia/homebox | 2026-12-01 |
| ntfy | https://github.com/binwiederhier/ntfy, https://github.com/binwiederhier/ntfy/releases | 2026-12-01 |
| Gotify | https://github.com/gotify/server, https://github.com/gotify/server/releases, https://gotify.net/docs/install | 2026-12-01 |
| Apprise | https://github.com/caronc/apprise, https://github.com/caronc/apprise/releases | 2026-12-01 |
