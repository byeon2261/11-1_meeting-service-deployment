# 서비스 배포 및 자동화 운영

## 5. 서비스 이미지 제작
...

### 공통 빌드 범위와 제외 규칙
...

### API 이미지 빌드와 캐시

이미지 생성: docker build -t 이미지:태그 빌드컨텍스트

backend 이미지 생성
```bash
docker build -f backend/Dockerfile -t meeting-api:v1 .
```

### React 빌드와 웹 Dockerfile
같은 프로젝트 루트에서 웹 이미지를 만든다.

```bash
docker build -f frontend/Dockerfile -t meeting-web:v1 .
```

**확인할 결과** · 로그에서 `npm ci` → `npm run build` → `COPY --from=build`를 찾는다. 화면 빌드가 성공하고 최종 Nginx 이미지에 결과 파일이 전달되어야 한다.

만들어진 웹 이미지를 목록에서 확인한다.

## 6. 컨테이너 네트워크와 서비스 실행

### 실행 환경변수와 외부 연결

![설명](https://img.notionusercontent.com/s3/prod-files-secure%2F2ed584e0-2b03-4eac-8d4b-4490d601f1ba%2F032ec9d1-1147-4da7-ac20-af6d6f37e048%2Fconfiguration-boundaries.png/size/w=2000?tok=eyJhbGciOiJFUzI1NiIsImtpZCI6IlI3dzVrRnREIiwidHlwIjoiSldUIn0.eyJzcGFjZUlkIjoiMmVkNTg0ZTAtMmIwMy00ZWFjLThkNGItNDQ5MGQ2MDFmMWJhIiwiZmlsZUlkIjoiMDMyZWM5ZDEtMTE0Ny00ZGE3LWFjMjAtYWY2ZDZmMzdlMDQ4IiwiYWN0b3IiOiJub3Rpb25fdXNlcjozZGJkODcyYi01OTRjLTgxN2ItOTg1MS0wMDAyMGY1NmY1ZWIiLCJyZWNvcmQiOiJibG9jazo0MjMyZmRiMS00MTQ4LTgwMGMtYThhMC1lN2FhZDA1N2RhODciLCJleHAiOjE3OTU2NTgyMDV9.Fxm4ICdJzdsahJZYi45cKOdiuofJbGYCWwzBKNKQaFRGQWdqBmLtkVwihQM3fHZA56oQYikK8hW9dTayndD-jw&imgBuildSrc=createSecureFileAccessTokenImageUrl&mtd=com)

### 네트워크와 API 실행

### 공유 네트워크

Docker 네트워크는 컨테이너를 연결하는 방식을 정한다. **Docker 호스트**는 컨테이너를 실행하는 Docker Engine 쪽 환경을 뜻한다. 대표적인 세 방식은 다음과 같다.

| 방식 | 연결 방식 |
| --- | --- |
| **bridge** | 컨테이너별 네트워크 공간을 유지하면서 같은 Docker 호스트의 컨테이너들을 가상 네트워크로 연결한다. |
| **host** | 컨테이너가 Docker 호스트의 네트워크 공간을 공유한다. |
| **none** | 외부 네트워크 연결 없이 실행한다. |

웹과 API는 **각자의 네트워크 공간을 유지하면서 서로 통신**해야 한다. 같은 Docker 실행 환경 안의 두 컨테이너를 연결하므로 **bridge**를 사용한다.

`docker network create`에서 네트워크 종류를 정하는 `--driver`를 생략하면 기본값인 **bridge**가 선택된다. 따라서 아래 명령은 `meeting-local`이라는 bridge 네트워크를 만든다. Docker의 네트워크 종류

프로젝트 루트에서 두 컨테이너가 함께 사용할 네트워크를 만든다.

```bash
docker network create meeting-local
```

**확인할 결과** · 네트워크 ID가 출력된다. 아직 API나 웹을 시작한 것은 아니며, 이 네트워크에 연결할 컨테이너를 이어서 만든다.

### API 컨테이너

준비한 `.env`의 값을 전달하고, API를 방금 만든 공유 네트워크에 연결해 실행한다.

```bash
docker run -d --name meeting-api --network meeting-local --network-alias api --env-file .env -p 127.0.0.1:8000:8000 meeting-api:v1
```
```
-d: 백그라운드 실행
--network-alias: 네트워크 별칭. 호출할때 해당 별칭을 사용하면 된다.
```

## 7. !! 11-2.... 레포에 작성.
### 믿기시지 않겠지만 11-2_compose-lab 레포에서 내용 참조


## 8. 일정 조정 서비스의 Compose 관리

<aside>
💡

**Compose로 일정 조정 서비스의 실행 조건과 준비 상태를 관리한다.**
수동 실행의 이미지·환경변수·포트·네트워크를 Compose 설정에 대응시킨다.
기존 이미지로 업무를 먼저 확인한 뒤, 빌드·준비 조건·프로세스 관리와 서비스별 변경을 연결한다.

</aside>

### 일정 조정 서비스와 실행 구성

먼저 API v1·웹 v2 이미지로 기존 업무가 이어지는지 확인한다. 이후 같은 파일에 빌드·준비 검사·프로세스 관리 조건을 더한다.

<aside>
💭

**수동 실행에서 지정한 값들은 Compose 파일의 어느 항목으로 옮겨질까?**
이미지·환경변수·웹의 중계 주소·게시 포트·공유 네트워크를 기존 명령과 대응시킨다.

</aside>

### 기존 이미지로 실행하는 기본 구성

루트의 `compose.yaml`을 다음 전체 내용으로 만든다. **첫 구성의 목적은 이미 만든 API v1·웹 v2를 수동 실행에서 Compose로 옮겨 동작을 확인하는 것**이다.

```yaml
name: meeting-service

services:
  api:
    image: meeting-api:v1
    env_file:
      - .env
    environment:
      SERVICE_HOST: 0.0.0.0
      SERVICE_PORT: "8000"
    expose:
      - "8000"
    networks:
      - service

  web:
    image: meeting-web:v2
    environment:
      API_UPSTREAM: http://api:8000
    ports:
      - "127.0.0.1:8080:8080"
    networks:
      - service

networks:
  service:
    driver: bridge
```

### 빌드와 실행 관리 조건의 추가

앞의 구성은 **이미 만들어 둔 이미지로 기존 서비스를 실행하는 단계**였다. 이제 같은 `compose.yaml`에 이미지를 다시 만드는 방법과 API의 준비를 기다리는 조건을 더한다. API와 함께 실행되는 MCP 프로세스의 종료 처리, 프로그램이 예기치 않게 끝났을 때의 재시작 정책도 이 파일에 기록한다.

**첫 구성의 이미지·환경변수·포트·네트워크는 유지하고, 반복해서 빌드하고 실행할 때 필요한 관리 조건을 추가한다.** 아래 전체 내용으로 같은 파일을 수정한다.


```yaml
name: meeting-service

services:
  api:
    image: meeting-api:v1
    build:
      context: .
      dockerfile: backend/Dockerfile
    env_file:
      - .env
    environment:
      SERVICE_HOST: 0.0.0.0
      SERVICE_PORT: "8000"
    expose:
      - "8000"
    init: true
    restart: unless-stopped
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - "import json; from urllib.request import urlopen; response = urlopen('http://127.0.0.1:8000/api/health', timeout=3); assert json.load(response)['status'] == 'ok'"
      interval: 10s
      timeout: 5s
      start_period: 20s
      retries: 5
    networks:
      - service

  web:
    image: meeting-web:v2
    build:
      context: .
      dockerfile: frontend/Dockerfile
    environment:
      API_UPSTREAM: http://api:8000
    ports:
      - "127.0.0.1:8080:8080"
    depends_on:
      api:
        condition: service_healthy
    restart: unless-stopped
    networks:
      - service

networks:
  service:
    driver: bridge 
```

### 컨테이너 교체와 외부 데이터의 수명

저장된 문의를 하나 확인한 뒤 이 프로젝트의 컨테이너와 네트워크를 제거하고, 같은 최종 구성으로 다시 시작한다.

```bash
docker compose down
docker compose up -d --wait
docker compose ps
```

같은 계정으로 로그인해 앞서 확인한 문의와 저장된 내역을 다시 읽는다. 계정·문의·예약은 외부 Supabase Auth·DB에서 관리하므로 Compose 컨테이너를 교체한 뒤에도 이어진다.

| 대상 | 현재 위치와 관리 판단 |
| --- | --- |
| API 코드·패키지·React 운영 파일·Nginx 템플릿 | 이미지. 소스·의존성·복사할 파일이 바뀌면 이미지를 빌드하고 컨테이너 교체 |
| API 환경변수·웹 중계 주소 | 컨테이너 생성 시 적용. 설정 변경 뒤 해당 서비스 재생성 |
| 계정·문의·일정·확정 예약 | 외부 Supabase Auth·DB. 컨테이너 수명과 별도로 보관·접근 권한·백업 관리 |
| API와 MCP가 조사 중 공유하는 원본 파일 | 해당 조사를 위한 임시 파일. 영구 예약 저장소와 구별 |


## 20. AWS 인증과 이미지 게시

### 이미지 게시와 실행 주체

**CI/CD와 GitHub Actions**에서 같은 커밋의 다섯 가지 일정 정책 검사·웹 빌드·Docker 이미지 빌드를 자동으로 확인했다. 이제 이 `verify` job 뒤에 AWS 인증과 이미지 게시를 연결한다. 내 PC에서 수행했던 ECR 게시를 GitHub Actions의 runner가 맡는 것이다. 이번 흐름은 **소스 검사 → AWS 임시 인증 → API·웹 이미지 제작 → 두 저장소 게시**다. 기존 EC2의 HTTPS 서비스는 현재 버전으로 계속 실행한다.

GitHub에는 **OIDC(OpenID Connect)**를 연결한다. OIDC는 외부 서비스가 발급한 신원을 확인하는 방식이다. GitHub가 “어느 저장소의 어떤 실행인가”를 담은 신원 정보를 발급하고, AWS가 이를 확인해 지정한 IAM 역할의 임시 접속 권한을 제공한다. **STS(Security Token Service)**는 이 임시 자격증명을 발급하는 AWS 서비스다. GitHub의 AWS OIDC 연결

### 준비 파일과 적용 단계

진행은 **GitHub 실행 신원 읽기 → AWS 콘솔에서 역할·권한 만들기 → GitHub에 역할 ARN 등록 → 이미지 게시 확인** 순서다. 실행할 코드·workflow는 아래 표의 경로에 저장하고, **정책 JSON은 해당 단계에서 AWS 콘솔에 직접 붙여 넣는다.** 정책용 로컬 JSON 파일은 만들지 않는다.

### GitHub 실행 신원의 확인

먼저 **GitHub가 이번 실행을 누구의 작업이라고 증명하는지** 확인한다. GitHub가 발급한 신원에서 저장소와 main 브랜치를 구별할 값을 읽고, 다음 AWS 역할 설정에서 사용할 기준으로 기록한다. 이 단계의 목표는 신원 관찰이며 AWS 접속은 뒤에서 진행한다. 저장소의 생성 시점이나 설정에 따라 신원 문자열에 소유자·저장소의 숫자 ID가 포함될 수 있으므로 이름만 보고 만들지 않는다. GitHub OIDC subject 형식

# AI 보안 및 가드레일 설계

## 7. 가드레일 통합과 회귀 검증

> 앞에서 입력·권한·사용자 확인·응답 검사를 따로 작성했다. 이제 **기존 서비스의 backend가 요청을 처리하는 자리**에 필요한 검사를 붙인다. 조회·일정 제안·사용자 확인·저장은 기존 코드를 이어 사용한다.
> 

### 출발점과 작업 위치

**VS Code에서 기존 개인 서비스 저장소를 열고, 이 페이지의 모든 작업을 그곳에서 진행한다.** 수업에서는 `C:/workspace/meeting-service-deployment`를 사용한다.  이후 명령은 모두 선택한 **서비스 저장소 루트**에서 실행한다.

#### 입력 판정과 기존 업무의 실행 경계

`tests/test_security.py`를 만들고 아래 코드를 넣는다. `TestClient`는 **별도 서버를 띄우지 않고 실제 FastAPI 앱에 요청을 보내는 도구**다. FastAPI·미들웨어·기존 `ScheduleService`는 실제 실행하고, 외부 연결이 필요한 부분에 다음 표본을 넣는다.

`HttpCase.setUp()`은 각 test마다 새 표본과 앱을 준비한다. 이후 `client.post()`·`client.get()`으로 요청하고 `assertEqual()` 등으로 결과를 비교한다. 이 준비 코드와 표본은 뒤의 응답 검사에서도 재사용한다. **문맥 판단의 정확도는 앞의 실제 모델 검사에서, 판단 이후의 HTTP 실행 경로는 여기서 확인한다.**

대표적으로 `test_context_denial_stops_before_business_model`을 먼저 읽는다. **거부 판정 준비 → 문의 전송 → 422 응답과 `engine.calls == 0` 확인** 순서다. `reviewer.calls`는 입력 검사 호출, `engine.calls`는 그 뒤 업무 모델 진입 횟수다. 정상·교육적 인용은 업무 1회, 거부·보류·검사 실패는 업무 0회다. message 없는 문의 생성은 입력 검사 모델을 호출하지 않는다.

| 입력 검사 묶음 | 개수 | 확인하는 경계 |
| --- | --- | --- |
| 공개 경로·인증·역할·소유 | 6 | 기존 접근 제한이 유지되는가 |
| 본문 크기·JSON | 2 | 형식 문제가 있으면 모델 호출 전에 멈추는가 |
| 정상·거부·인용·보류·검사 오류 | 5 | 정책 결과에 따라 업무 진입이 달라지는가 |
| 사용자 확인 없는 확정 | 1 | 기존 확정 검사를 우회하지 못하는가 |
| 보안 로그 | 1 | 요청 ID·사유는 남기고 원문은 남기지 않는가 |

아래 15개는 준비된 연결 검사다. 대표 검사에서 읽은 **준비 → 요청 → 응답·실행 횟수 확인** 구조를 각 test 이름과 연결한다.

### 2. 에이전트 입력과 도구 결과의 PII 처리

일정 조회에는 참석자·날짜·시간·회의실 조건이 필요하지만 연락처와 인증값은 필요하지 않다. 사용자 문의나 도구 반환값에 섞인 **이메일·휴대전화번호·Bearer 토큰·sk- 형식 API 키**를 모델에 전달하기 전에 가린다. 이름·참석자 ID·회의실 ID·조회 시각은 유지한다. 실제 DB에 새 연락처 필드를 추가하는 실습은 아니다.

```bash
uv run --project backend --frozen python tests/test_agent_guardrails.py PIIChecks
```

`Ran 2 tests`와 `OK`를 확인한다. 첫 검사는 사용자·도구 메시지에서 세 유형의 원래 값이 사라지고 네 값에 가림 표시가 생기는지 확인한다. 두 번째 검사는 이름·업무 ID·날짜·시각이 유지되는지 확인한다. 표본 연락처·키는 모두 가상 값이다.

## 8. 보안 정책 설계와 통합 검증

<aside>
🎯

보안 판단을 설계하고 AI로 구현한다.

작은 업무 비서에 입력·도구 권한·사용자 확인·정보 보호·응답 검사를 연결한다. 코드 작성에는 AI 도구를 활용하되, 무엇을 허용하고 막을지와 그 동작을 증명할 테스트는 직접 결정한다.

</aside>

### 상황 · 회의 직전의 자료 공유 요청

! 12. 디렉토리에서 작업 진행. !


## 9. 보안 적용 서비스의 배포·운영 검증·자원 정리

<aside>
🎯

보안 검사를 실제 서비스에서도 확인하고 사용한 자원을 정리한다.

기존 일정 서비스에 연결한 가드레일을 기존 CI/CD로 배포한다. 검사 통과·배포 버전·실제 사용자 응답을 구분해 확인한 뒤, 필요한 기록을 보관하고 수업용 자원을 정리한다.

</aside>

#### 기존 workflow의 보안 검사 단계

`.github/workflows/ci-cd.yaml`을 열고 **jobs → verify → steps**에서 기존 `Check scheduling policies` 바로 다음에 아래 두 step을 추가한다. 이미 있다면 중복으로 넣지 않는다.

```yaml
      - name: Check HTTP security boundaries
        run: uv run --project backend --no-sync python tests/test_security.py

      - name: Check agent guardrails
        run: uv run --project backend --no-sync python tests/test_agent_guardrails.py
```