"""Loopback authority and same-origin API checks before body/auth processing.

Host validation matters even on a loopback listener (for example DNS rebinding).
Origin checks supplement owner sessions/CSRF; header-free local clients still
need authentication. Forwarded headers never extend the host allowlist.
"""
from urllib.parse import urlsplit

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


def _authority(value: str, scheme: str) -> tuple[str, int] | None:
    if len(value) > 255 or any(character in value for character in " /\\?#@\t\r\n"):
        return None
    try:
        parsed = urlsplit(scheme + "://" + value)
        if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            return None
        port = parsed.port
        # Require canonical literal authority, with an optional numeric port.
        host = "[::1]" if parsed.hostname == "::1" else parsed.hostname
        if value.lower() not in {host, host + ":" + str(port)}:
            return None
        if port is not None and not 1 <= port <= 65535:
            return None
        return parsed.hostname, port if port is not None else (443 if scheme == "https" else 80)
    except ValueError:
        return None


class LocalBoundary:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        hosts = [value.decode("latin-1") for key, value in scope["headers"] if key.lower() == b"host"]
        scheme = scope.get("scheme", "http")
        authority = _authority(hosts[0], scheme) if len(hosts) == 1 and scheme in {"http", "https"} else None
        status = 400 if authority is None else None
        if status is None and scope.get("path", "").startswith("/api/"):
            origins = [value.decode("latin-1") for key, value in scope["headers"] if key.lower() == b"origin"]
            sites = [value.decode("latin-1") for key, value in scope["headers"] if key.lower() == b"sec-fetch-site"]
            if origins:
                try:
                    origin = urlsplit(origins[0])
                    valid = (len(origins) == 1 and len(origins[0]) <= 2048
                        and origins[0] == scheme + "://" + origin.netloc
                        and origin.scheme == scheme and not origin.path
                        and not origin.query and not origin.fragment
                        and _authority(origin.netloc, scheme) == authority)
                except ValueError:
                    valid = False
                if not valid:
                    status = 403
            if sites and (len(sites) != 1 or sites[0] not in {"same-origin", "none"}):
                status = 403
        if status is not None:
            response = JSONResponse({"detail": "invalid_local_request"}, status_code=status,
                headers={"Cache-Control": "no-store"})
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
