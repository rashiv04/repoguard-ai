from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse


class BodyLimit:
    """Bound streamed bodies before multipart parsing, including chunked transfers."""

    def __init__(self, app, max_bytes):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        length = dict(scope.get("headers", [])).get(b"content-length", b"0")
        try:
            excessive = int(length) > self.max_bytes
        except ValueError:
            excessive = True
        if excessive:
            return await JSONResponse({"detail": "Request body limit"}, 413)(
                scope, receive, send
            )
        consumed = 0

        async def bounded():
            nonlocal consumed
            message = await receive()
            if message["type"] == "http.request":
                consumed += len(message.get("body", b""))
                if consumed > self.max_bytes:
                    raise HTTPException(413, "Request body limit")
            return message

        await self.app(scope, bounded, send)
