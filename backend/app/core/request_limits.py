"""Request body size limit, applied before any route reads the body."""

from starlette.responses import JSONResponse

# A complete /predict payload is under 1 KiB.
MAX_REQUEST_BODY_BYTES = 64 * 1024


class RequestBodyLimitMiddleware:
    """Return HTTP 413 for bodies over the limit, including chunked bodies."""

    def __init__(self, app, max_bytes: int = MAX_REQUEST_BODY_BYTES):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_lengths = []
        has_transfer_encoding = False
        for name, value in scope["headers"]:
            if name == b"transfer-encoding":
                has_transfer_encoding = True
            elif name == b"content-length":
                if not value or len(value) > 10 or not value.isdigit():
                    await self._reject(
                        scope,
                        receive,
                        send,
                        status_code=400,
                        detail="Invalid Content-Length header",
                    )
                    return
                content_lengths.append(int(value))

        if has_transfer_encoding and content_lengths:
            await self._reject(
                scope,
                receive,
                send,
                status_code=400,
                detail="Conflicting framing headers",
            )
            return
        if len(set(content_lengths)) > 1:
            await self._reject(
                scope,
                receive,
                send,
                status_code=400,
                detail="Conflicting Content-Length headers",
            )
            return
        if content_lengths and content_lengths[0] > self.max_bytes:
            await self._reject(scope, receive, send)
            return

        # Buffering is bounded by max_bytes, and lets chunked bodies get a clean 413.
        body = bytearray()
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > self.max_bytes:
                await self._reject(scope, receive, send)
                return
            body += chunk
            more_body = message.get("more_body", False)

        replayed = False

        async def replay():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)

    @staticmethod
    async def _reject(
        scope,
        receive,
        send,
        status_code: int = 413,
        detail: str = "Request body too large",
    ):
        response = JSONResponse(status_code=status_code, content={"detail": detail})
        await response(scope, receive, send)
