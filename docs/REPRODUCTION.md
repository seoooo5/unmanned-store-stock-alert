#원본 Grocy 재현 기록
- 확인 날짜: 2026-11-30 / 담당: 김경민
- Grocy 프로그램 버전: 4.7.1(릴리스 날짜: 2026/09/04)
- Docker 이미지: (REPOSITORY):(TAG) lscr.io/linuxserver/grocy:latest, IMAGE ID: 51e27435a923

## 1. Grocy 실행
1. cp .env.example .env
2. docker compose up -d grocy
3. 브라우저에서 http://localhost:9283 접속, 기본 비밀번호는 변경 카톡에 올려 뒀음

## 2. 장소, 수량 단위 확인
![장소](img/01-location.png)
![단위](img/02-quantity_unit.png)

## 3. 상품 생성과 최소 재고량 설정
![상품 편집](img/03-product.png)

## 4. 입고 -> 소비 -> 부족 표시
1. 구매 메뉴에서 10개 입고
![입고 후](img/04-purchase.png)
2. 소비 메뉴에서 3개씩 두 번 소비(남은 수 4개, 최소 수량 5)
3. 재고 개요에서 부족 표시 확인:(파란 라벨)
![소비 후 부족 표시](img/05-consume.png)

## 5. 푸시 알림 자체 제공 여부
확인 하지 못했음

## ntfy 실행, 구독
- 확인 날짜: 2026-12-01 / 담당: B
- Docker 이미지: REPOSITORY:TAG-> binwiederhier/ntfy:latest IMAGE ID: 874299b207a9 
1. docker compose up -d ntfy
2. curl http://localhost:8080/v1/health → {"healthy":true,"role":"active"}
3. .env의 NTFY_TOPIC을 추측하기 어려운 이름으로 변경 (이름은 문서에 쓰지 않았음)
4. 브라우저에서 http://localhost:8080 열고 토픽 구독, 알림 권한 허용
5. curl -d "테스트 메시지" http://localhost:8080/(토픽) → 브라우저에 알림 표시
![ntfy 알림 화면](img/06-ntfy-notification.png)

### HTTPS 필요 여부 확인
- 시험 조건: (예: localhost로 HTTP 접속)
- 결과:(알림이 떴다)

### 스마트폰 구독
- 브라우저 구독으로 대체

## Nginx HTTPS 접속 (B-8)

- 확인 날짜: 2026-12-07 / 담당: 김경민
- Nginx를 쓰는 이유: Grocy, ntfy, Nginx, Docker Compose를 설정 파일 하나로 통합하고 HTTPS 접속 환경을 구성해 보는 실습이다.
- 범위: https://localhost:9443 에서 Grocy 로그인 화면이 뜨는 것까지 

1. sh scripts/make_cert.sh (자체 서명 인증서 생성, nginx/certs/는 Git에 올리지 않음)
2. nginx.conf의 /ntfy/ 블록 삭제 (Grocy 로그인 화면만 목표라 불필요)
3. docker compose up -d nginx
4. 브라우저에서 https://localhost:9443 → '안전하지 않음' 경고 통과 → Grocy 로그인 화면 확인
![HTTPS로 접속한 Grocy 로그인 화면](img/07-nginx-https.png)

### 막힌 점과 해결
- 증상: 브라우저에서 https://localhost:9443 접속 시 "Unable to connect"
- 확인: curl -k -I 결과 302 응답의 Location이 https://localhost/stockoverview (포트 9443 누락)
- 원인: nginx.conf가 proxy_set_header Host $host 로 포트 없이 Host를 넘겨, Grocy가 포트 없는 주소로 이동시킴
- 해결: Host를 $http_host 로 바꾸고 proxy_redirect 추가 → Location이 https://localhost:9443/... 로 바뀜

## 전체 Docker Compose 실행 (B-9)

- 확인 날짜: 2026-12-07 / 담당: 김경민 / 김경민의 VM
- 설정 수정: 없음 (docker-compose.yml, Dockerfile 그대로 실행됨)
- 데모 상품: (setup-demo로 6개 등록 성공)
- TEST  상품 처리: (그대로 둠)

1. docker compose up -d --build → grocy, ntfy, nginx, alerter 모두 Up
2. docker compose logs -f alerter → '조회 완료'가 (10초) 간격으로 반복
   ![alerter 로그](img/07-alerter-log.png)
3. docker compose --profile sim run --rm simulator → (1분 뒤) 구독 화면에 부족 알림 도착
   ![부족 알림](img/08-low-stock-alert.png)
4. ./data 에 sim_events.csv, alert_events.csv 생성 확인

### 막힌 점과 해결
- 없음

### 참고
- C-9가 Merge되면 git pull 후 docker compose up -d --build 로 다시 확인한다.

### 새 VM에서 테스트
### 결과
- 성공
-README.md, RUNBOOK.md 조금 더 상세히 기술하여 수정
