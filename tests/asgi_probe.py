"""Small standard-library ASGI request helper for local API tests."""

import asyncio
import json
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class ASGIResult:
    status: int
    headers: dict[str, str]
    body: bytes

    def json(self):
        return json.loads(self.body)


def request(app, method: str, target: str, *, body: bytes = b"",
            headers: tuple[tuple[bytes, bytes], ...] = ()) -> ASGIResult:
    """Send one complete HTTP request to an ASGI app without an HTTP client package."""
    parsed = urlsplit(target)
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": method, "scheme": "http", "path": parsed.path,
        "raw_path": parsed.path.encode("ascii"),
        "query_string": parsed.query.encode("ascii"),
        "headers": list(headers), "client": ("127.0.0.1", 12345),
        "server": ("127.0.0.1", 8000), "root_path": "", "state": {},
    }

    async def run():
        delivered = False
        messages = []
        response_complete = asyncio.Event()

        async def receive():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": body, "more_body": False}
            await response_complete.wait()
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                response_complete.set()

        await app(scope, receive, send)
        starts = [item for item in messages if item["type"] == "http.response.start"]
        if len(starts) != 1:
            raise AssertionError("ASGI app did not send one response start")
        response = starts[0]
        response_headers = {key.decode("latin1"): value.decode("latin1")
                            for key, value in response["headers"]}
        content = b"".join(item.get("body", b"") for item in messages
                           if item["type"] == "http.response.body")
        return ASGIResult(response["status"], response_headers, content)

    return asyncio.run(run())
