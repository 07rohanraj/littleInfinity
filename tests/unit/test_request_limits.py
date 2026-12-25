from __future__ import annotations

import asyncio
import json

import pytest

from littleinfinity.api.request_limits import RequestSizeLimit


def exercise(headers: list[tuple[bytes, bytes]], body: bytes = b"") -> list[dict]:
    async def receive() -> dict:
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message: dict) -> None:
        messages.append(message)

    messages: list[dict] = []

    async def app(scope, receive, send) -> None:
        await receive()
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    asyncio.run(RequestSizeLimit(app)(
        {"type": "http", "method": "POST", "path": "/api", "headers": headers},
        receive,
        send,
    ))
    return messages


def test_malformed_and_negative_content_length_fail_closed() -> None:
    for raw in (b"abc", b"-1"):
        messages = exercise([(b"content-length", raw)])
        assert messages[0]["type"] == "http.response.start"
        assert messages[0]["status"] == 400
        body = json.loads(messages[1]["body"])
        assert body == {"detail": "invalid_content_length"}
        headers = dict(messages[0]["headers"])
        assert headers[b"cache-control"] == b"no-store"


def test_small_body_and_invalid_limit_configuration() -> None:
    messages = exercise([(b"content-length", b"2")], b"ok")
    assert messages[0]["status"] == 200
    with pytest.raises(ValueError, match="invalid_request_body_limit"):
        RequestSizeLimit(lambda scope, receive, send: None, max_bytes=0)
