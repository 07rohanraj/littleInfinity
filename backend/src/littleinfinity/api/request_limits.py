"""Bounded JSON/API request bodies before application parsing."""
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MAX_REQUEST_BYTES = 1_048_576


class _RequestTooLarge(Exception):
    pass


class RequestSizeLimit:
    """Reject oversized bodies by declared length and by actual streamed bytes."""

    def __init__(self, app: ASGIApp, *, max_bytes: int = MAX_REQUEST_BYTES):
        if type(max_bytes) is not int or max_bytes < 1:
            raise ValueError("invalid_request_body_limit")
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        declared = Headers(scope=scope).get("content-length")
        if declared is not None:
            try:
                length = int(declared)
            except ValueError:
                await self._reject(scope, receive, send, 400, "invalid_content_length")
                return
            if length < 0:
                await self._reject(scope, receive, send, 400, "invalid_content_length")
                return
            if length > self.max_bytes:
                await self._reject(scope, receive, send, 413, "request_too_large")
                return

        received = 0
        response_started = False

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _RequestTooLarge()
            return message

        async def tracking_send(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracking_send)
        except _RequestTooLarge:
            if response_started:
                raise
            await self._reject(scope, receive, send, 413, "request_too_large")

    @staticmethod
    async def _reject(scope: Scope, receive: Receive, send: Send, status: int, code: str) -> None:
        response = JSONResponse(
            {"detail": code},
            status_code=status,
            headers={"Cache-Control": "no-store"},
        )
        await response(scope, receive, send)
