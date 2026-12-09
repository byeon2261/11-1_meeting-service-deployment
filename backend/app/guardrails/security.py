"""기존 인증·소유권·업무 처리를 유지하며 HTTP 요청 입구를 검사한다."""
import json
import logging
from fastapi.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from ..auth import AuthError, bearer_token
from .security_policy import MAX_BODY_BYTES, MEMBER_ACTIONS, input_reasons

logger = logging.getLogger("schedule.security")


def protected_path(path):
    return path == "/api/events" or path == "/api/sessions" or path.startswith("/api/sessions/")


def audit(scope, decision, reason):
    # 원문·토큰을 남기지 않고 기존 HTTP 요청 ID로 정책 판단을 연결한다.
    logger.info("stage=security decision=%s reason=%s http_request_id=%s",
                decision, reason, scope.get("state", {}).get("request_id", "-"))


async def deny(scope, receive, send, code, reason):
    # 다음 API를 호출하지 않고 여기서 보류 응답을 만든다. send를 통해 클라이언트에 전달된다.
    audit(scope, "deny", reason)
    response = JSONResponse(status_code=code, content={"status": "security_review", "code": reason,
        "detail": "요청 또는 응답의 보안 조건을 확인해주세요.",
        "request_id": scope.get("state", {}).get("request_id")},
        headers={"Cache-Control": "no-store"})
    await response(scope, receive, send)


class ScheduleInputMiddleware:
    """통과한 요청만 기존 API로 전달한다. 응답 내용 검사는 여기서 하지 않는다."""
    def __init__(self, app, *, application):
        # self.app은 다음 처리 단계, self.application은 auth·store·engine이 있는 원래 FastAPI 앱이다.
        self.app, self.application = app, application

    async def __call__(self, scope, receive, send):
        # 입력 1 · 대상 경로: __call__은 요청마다 실행된다. scope에서 종류·경로·메서드를 읽는다.
        if scope["type"] != "http" or not protected_path(scope.get("path", "")):
            return await self.app(scope, receive, send)
        # 입력 2 · 신원·역할: 기존 인증을 재사용하고 같은 요청의 state에 확인 결과를 둔다.
        state = scope.setdefault("state", {})
        try:
            headers = dict(scope.get("headers", []))
            try:
                authorization = headers.get(b"authorization", b"").decode("ascii")
            except UnicodeDecodeError as exc:
                raise AuthError("로그인한 뒤 다시 시도해주세요.", code="LOGIN_REQUIRED") from exc
            user = await self.application.state.auth.verify(bearer_token(authorization))
        except AuthError as exc:
            audit(scope, "deny", "authentication_required")
            response_headers = {"Cache-Control": "no-store"}
            if exc.status_code == 401:
                response_headers["WWW-Authenticate"] = "Bearer"
            response = JSONResponse(status_code=exc.status_code,
                content={"status": "unauthorized" if exc.status_code == 401 else "auth_error",
                         "code": exc.code, "detail": exc.detail, "request_id": state.get("request_id")},
                headers=response_headers)
            return await response(scope, receive, send)
        state["account"] = user  # 기존 account 의존성이 같은 인증 결과를 사용한다.
        member = await run_in_threadpool(self.application.state.store.get_membership, user["id"])
        action = "read" if scope["method"] in {"GET", "HEAD"} else "write"
        if not member or action not in MEMBER_ACTIONS.get(member.get("role"), set()):
            return await deny(scope, receive, send, 403, "role_denied")

        # 입력 3 · 본문: POST 등 쓰기 요청의 body를 읽는다. GET 조회에는 이 구간을 적용하지 않는다.
        if action == "write":
            # receive()는 본문 조각을 돌려준다. more_body=False까지 모으되 크기 한도를 먼저 검사한다.
            chunks, size = [], 0
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                size += len(chunk)
                if size > MAX_BODY_BYTES:
                    return await deny(scope, receive, send, 413, "body_too_large")
                chunks.append(chunk)
                if not message.get("more_body", False):
                    break
            body = b"".join(chunks)
            if body:
                try:
                    payload = json.loads(body)
                except (ValueError, UnicodeError):
                    return await deny(scope, receive, send, 422, "invalid_json")
                # 기존 engine.model을 재사용한다. 동기 Guard·모델 검사는 작업 스레드에서 실행한다.
                # 입력 4 · 정책: 이유가 없으면 통과한다. 동기 검사는 작업 스레드에서 실행하고 결과를 기다린다.
                reasons = await run_in_threadpool(input_reasons, payload, self.application.state.engine.model)
                if reasons:
                    code = 503 if reasons[0] == "input_check_unavailable" else 422
                    return await deny(scope, receive, send, code, reasons[0])
            # 입력 5 · 본문 재전달: 앞에서 읽은 body를 기존 API가 읽을 수 있게 한 번 돌려준다.
            # replay는 HTTP 재전송이나 모델 재시도가 아니다. 이번 요청의 본문 전달 함수를 바꾼다.
            original_receive, replayed = receive, False

            async def replay():
                nonlocal replayed
                if not replayed:
                    replayed = True
                    return {"type": "http.request", "body": body, "more_body": False}
                return await original_receive()
            receive = replay  # 검사 때 읽은 본문을 기존 API에도 한 번 전달한다.

        # 입력 6 · 기존 업무 연결: send로 나가는 응답의 시작 메시지에 공통 로그·no-store를 덧붙인다.
        async def add_no_store_header(message):
            if message["type"] == "http.response.start":
                audit(scope, "allow", "policy_passed" if message["status"] < 400 else "business_rejected")
                message["headers"] = [(k, v) for k, v in message.get("headers", [])
                                      if k.lower() != b"cache-control"]
                message["headers"] += [(b"cache-control", b"no-store")]
            await send(message)

        # 위에서 return으로 거부되지 않은 요청만 다음 단계로 넘긴다. 소유권·확정·저장은 기존 API가 검사한다.
        await self.app(scope, receive, add_no_store_header)


def install_security(app):
    """create_app에서 FastAPI 생성 직후 호출한다."""
    app.add_middleware(ScheduleInputMiddleware, application=app)