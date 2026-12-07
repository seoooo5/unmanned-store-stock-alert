# 실행 순서 (실제 Grocy / ntfy 연결)

> 이 문서는 팀원 VM에서 실제 Grocy·ntfy·Nginx로 확인한 순서입니다. 확인 날짜와 화면은 `docs/REPRODUCTION.md` 를 보세요.
> 각 단계의 "확인" 항목이 통과하는지 직접 보고, 안 되면 오류 메시지 전체를 Issue 로 기록하세요.
> 명령은 **한 줄에 하나씩** 입력합니다. `#` 뒤는 설명이라 입력하지 않습니다.

## 0. 준비 (새 Ubuntu VM 기준)

### 0-1. 필요한 것
- Ubuntu VM (예: 24.04 LTS), 인터넷 연결, 디스크 여유 10GB 이상, 메모리 4GB 이상 권장
- Git, **Docker Engine**, Docker Compose 플러그인, Python 3.9 이상

### 0-2. Git 설치
```bash
sudo apt update
sudo apt install -y git
git --version
```

### 0-3. Docker Engine 설치
- **Docker Desktop 이 아니라 Docker Engine 을 설치합니다.** Docker Desktop 은 VM 안에 가상 머신을 하나 더 띄우는 방식이라 VMware VM 에서는 동작하지 않을 수 있고, 팀 환경과도 다릅니다. `.deb` 파일을 내려받지 않습니다.
- 공식 문서 https://docs.docker.com/engine/install/ubuntu/ 의 **"Install using the apt repository"** 순서대로 설치합니다. 명령은 버전에 따라 바뀔 수 있으니 공식 페이지에서 복사합니다.
- 설치할 패키지에 `docker-compose-plugin` 이 포함되어 있어야 `docker compose` 명령을 쓸 수 있습니다.

설치 후 sudo 없이 docker 를 쓰도록 그룹에 추가합니다.
```bash
sudo usermod -aG docker $USER
```
**로그아웃 후 다시 로그인합니다** (재부팅이 가장 확실). 이 단계를 빼면 `permission denied` 오류가 납니다.

확인 (한 줄씩 입력):
```bash
docker run hello-world
docker compose version
python3 --version
```
- `Hello from Docker!` 가 출력되고, Compose 버전이 나오고, Python 이 3.9 이상이면 됩니다.

### 0-4. 저장소 받기
```bash
git clone https://github.com/seoooo5/unmanned-store-stock-alert.git
cd unmanned-store-stock-alert
```
- 저장소가 비공개(Private)이면 비밀번호 자리에 GitHub 계정 비밀번호가 아니라 **Personal Access Token** 을 넣어야 합니다 (GitHub → Settings → Developer settings → Personal access tokens).
- 이후 모든 명령은 이 폴더 안에서 실행합니다. 위치는 `pwd` 로 확인합니다.

### 0-5. .env 만들기
```bash
cp .env.example .env
nano .env
```
- `GROCY_URL`, `NTFY_URL` 은 `localhost` 그대로 둡니다.
- `NTFY_TOPIC` 은 **추측하기 어려운 이름**으로 바꿉니다 (예: `store-alert-` 뒤에 무작위 영문·숫자 10자). 토픽 이름을 아는 사람은 누구나 알림을 볼 수 있어 비밀번호 역할을 합니다.
- 값에 따옴표나 앞뒤 공백을 넣지 않습니다. 예: `NTFY_TOPIC=store-alert-k7x92qmw4p`
- `GROCY_API_KEY` 는 2단계에서 채웁니다.
- 저장: `Ctrl+O` → Enter, 종료: `Ctrl+X`
- `.env` 는 Git 에 올리지 않습니다. `git status` 에 나타나지 않아야 정상입니다.

## 1. Grocy 실행 (원본 재현, Level 2)
```bash
docker compose up -d grocy
docker compose ps
```
- 처음에는 이미지를 내려받느라 몇 분 걸립니다.
- 확인: `docker compose ps` 에서 grocy 가 `Up`
- 확인: VM 브라우저에서 `http://localhost:9283` → 로그인 화면. 기본 계정은 이미지 문서 기준 `admin / admin`.
- **바로 비밀번호를 바꿉니다** (설정 메뉴 → 사용자 관리). 새 비밀번호는 저장소나 문서에 쓰지 않습니다.

## 2. API 키 만들기
1. 브라우저에서 `http://localhost:9283/manageapikeys` 를 엽니다.
2. 키를 추가하고 복사합니다.
3. `nano .env` 로 열어 `GROCY_API_KEY=` 바로 뒤에 붙여 넣습니다 (공백·따옴표 없이).

키는 비밀입니다. 채팅·Issue·스크린샷에 올리지 않습니다.

## 3. 장소와 수량 단위 확인
Grocy 에 "장소(location)"와 "수량 단위"가 하나 이상 있어야 `setup-demo` 가 상품을 만들 수 있습니다.
설정 메뉴 → 마스터 데이터에서 확인하고, 없으면 하나씩 만듭니다 (예: 장소 "매장 선반", 단위 "개").

## 4. ntfy 실행과 구독
```bash
docker compose up -d ntfy
curl http://localhost:8080/v1/health
```
- 확인: health 요청에 JSON 응답이 옵니다.

구독:
1. 토픽 이름을 확인합니다.
   ```bash
   grep NTFY_TOPIC .env
   ```
2. VM 브라우저에서 `http://localhost:8080` → **Subscribe to topic** → 1번에서 나온 이름을 **복사해서 붙여 넣습니다**. 직접 타이핑하면 오타로 알림이 안 보일 수 있습니다.
3. 알림 권한을 묻는 창이 뜨면 **허용**합니다. 탭은 닫지 않습니다.

스마트폰 앱으로 구독하려면 폰이 VM 에 접속할 수 있는 네트워크 설정이 필요합니다(환경마다 다름). 안 되면 브라우저 구독으로 확인합니다.

## 5. 연결 확인
```bash
python3 -m storealert check
python3 -m storealert test-notify
```
- 확인: `check` 가 `[OK]` 두 줄(Grocy, ntfy)을 출력합니다.
- 확인: `test-notify` 후 구독한 브라우저 화면에 알림이 뜹니다.

## 6. 데모 데이터
```bash
python3 -m storealert status
python3 -m storealert setup-demo
python3 -m storealert status
```
- `setup-demo` 는 **한 번만** 실행합니다. 이미 상품이 있으면 중복으로 만들어질 수 있으니 먼저 `status` 로 확인합니다.
- 확인: `status` 에 아래 6개 상품이 모두 '정상'으로 나옵니다.

| 상품 | 최소 재고량 | 처음 재고 |
|---|---|---|
| 콜라 | 5 | 12 |
| 생수 | 10 | 20 |
| 과자 | 5 | 10 |
| 라면 | 6 | 12 |
| 아이스크림 | 8 | 16 |
| 캔커피 | 4 | 8 |

상품 생성 API 의 필드는 Grocy 버전에 따라 다를 수 있습니다. `setup-demo` 가 실패하면 오류 메시지를 Issue 에 남기고, Grocy 웹에서 위 표대로 직접 등록합니다. **최소 재고량을 꼭 입력합니다** (0이면 알림 대상이 아님).

## 7. 알림 시험
터미널 2개를 엽니다 (`Ctrl+Shift+T`).

터미널 1:
```bash
python3 -m storealert watch --interval 10
```
터미널 2:
```bash
python3 -m storealert simulate --seed 42 --interval 5 --count 30
```
- 재고가 줄다가 최소 재고량 이하가 되면 구독 화면에 알림이 옵니다. 알림에는 권장 보충량이 함께 표시됩니다.
- 끝낼 때는 터미널 1에서 `Ctrl+C`

결과 확인과 보충:
```bash
python3 -m storealert report
python3 -m storealert restock
```

## 8. 전체를 Compose 로 (Level 3 통합)
```bash
sh scripts/make_cert.sh
docker compose up -d --build
docker compose ps
```
- `make_cert.sh` 는 Nginx 용 실습 인증서를 만듭니다. `nginx/certs/` 는 Git 에 올리지 않습니다.
- 확인: grocy, ntfy, nginx, alerter 가 모두 `Up` (simulator 는 목록에 없는 것이 정상)

알림 모듈 로그 보기:
```bash
docker compose logs -f alerter
```
- 확인: '조회 완료' 줄이 주기적으로 찍힙니다.
- 로그 보기를 멈출 때는 `Ctrl+C` (컨테이너는 계속 실행됨)

다른 터미널에서 시뮬레이터 실행:
```bash
docker compose --profile sim run --rm simulator
python3 -m storealert report --sim-log data/sim_events.csv --alert-log data/alert_events.csv
```
- 확인: 조회 간격 안에 구독 화면에 부족 알림이 옵니다.
- 확인: `./data` 에 `sim_events.csv`, `alert_events.csv` 가 생깁니다.

접속 주소:
- Grocy 직접: `http://localhost:9283`
- Nginx 경유: `https://localhost:9443` (**https**)
  - "잠재적인 보안 위협" 경고가 뜨는 것이 정상입니다 (실습용 자체 서명 인증서).
  - **고급(Advanced) → 위험을 감수하고 계속(Accept the Risk and Continue)** 을 누르면 Grocy 로그인 화면이 나옵니다.

## 문제 해결
| 증상 | 확인 |
|---|---|
| `sudo apt install ./docker-desktop...deb` 오류 | Docker Desktop 이 아니라 Docker Engine 을 설치한다 (0-3) |
| `docker: invalid reference format` | 명령을 쉼표로 이어 쓰지 않았는지. 한 줄에 하나씩 입력 |
| docker 실행 시 `permission denied` | docker 그룹 추가 후 **재로그인**했는지. `groups` 에 docker 가 있는지 |
| `failed to connect to the docker API at unix:///run/user/.../podman/podman.sock` | `echo $DOCKER_HOST` 확인 → `unset DOCKER_HOST`, `~/.bashrc` 등에서 해당 줄 삭제. 또는 `docker context use default` |
| `check` 에서 Connection refused | 명령을 실행한 VM 에서 grocy·ntfy 가 Up 인지 (`docker compose ps`). `localhost` 는 명령을 실행한 VM 자신을 뜻함 |
| `check` 에서 Grocy 401/403 | API 키를 다시 복사, 앞뒤 공백 확인. 이 VM 의 Grocy 에서 발급한 키인지 확인 |
| `test-notify` 는 성공인데 알림이 안 보임 | 구독한 토픽과 `.env` 의 `NTFY_TOPIC` 이 글자까지 같은지. 따옴표 여부. 브라우저 알림 권한 |
| 알림이 계속 반복 | `data/alert_state.json` 이 저장되는지(권한/경로) |
| `https://localhost:9443` 에서 Unable to connect | `curl -k -I https://localhost:9443` 의 `Location` 에 `:9443` 이 빠졌는지. `nginx.conf` 에 `proxy_set_header Host $http_host;` 가 있는지 |
| 인증서 경고 | 실습용 자체 서명이라 정상. 코드에서 https 로 접속할 때만 `VERIFY_TLS=false` |
| VM 에서 인터넷이 안 됨 (게이트웨이 Unreachable) | VMware 네트워크 어댑터가 Connected·NAT 인지, Windows 의 VMware NAT Service 가 실행 중인지 |
