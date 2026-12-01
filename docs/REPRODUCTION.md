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
- 결과:(알림이 떴다

### 스마트폰 구독
- 브라우저 구독으로 대체
