import pytest
from starlette.datastructures import State, URL

from nexelpy import Vsocket, WebSocket
from nexelpy.mediator.request_proxy.request_object import (
    reset_websocket,
    reset_websocket_message,
    set_websocket,
    set_websocket_message,
)
from nexelpy.mediator.websocket.connections import WebSocketConnections


class FakeWebSocket:
    def __init__(self):
        from types import SimpleNamespace

        self.app = SimpleNamespace(
            root_Path="/tmp",
            is_local=False,
            websocket_connections=WebSocketConnections(),
        )
        self.scope = {"type": "websocket", "app": self.app}
        self.query_params = {}
        self.headers = {}
        self.cookies = {}
        self.path_params = {}
        self.client = None
        self.state = State()
        self.url = URL("ws://test/ws")
        self.sent = []
        self.closed = None

    async def send_json(self, data):
        self.sent.append(("json", data))

    async def send_text(self, text):
        self.sent.append(("text", text))

    async def send_bytes(self, data):
        self.sent.append(("bytes", data))

    async def close(self, code=1000, reason=""):
        self.closed = (code, reason)


@pytest.fixture
def ws_context():
    ws = FakeWebSocket()
    token = set_websocket(ws)
    try:
        yield ws
    finally:
        reset_websocket(token)


@pytest.mark.asyncio
async def test_classic_websocket_send_and_response_helpers(ws_context):
    x = WebSocket("/tmp/main.py")
    await x.send_json({"a": 1})
    await x.send_text("hello")
    await x.send_bytes(b"raw")
    await x.send({"auto": True})
    await x.send("auto-text")
    await x.send(b"auto-bytes")
    await x.close(1001, "bye")

    assert ws_context.sent == [
        ("json", {"a": 1}),
        ("text", "hello"),
        ("bytes", b"raw"),
        ("json", {"auto": True}),
        ("text", "auto-text"),
        ("bytes", b"auto-bytes"),
    ]
    assert ws_context.closed == (1001, "bye")
    assert x.RESPONSE_json(a=1) == {"a": 1}
    assert x.RESPONSE_text("t") == "t"
    assert x.RESPONSE_bytes(b"b") == b"b"
    assert x.RESPONSE({"x": 1}) == {"x": 1}


@pytest.mark.asyncio
async def test_classic_websocket_receive_helpers(ws_context):
    x = WebSocket("/tmp/main.py")

    token = set_websocket_message(
        {"type": "websocket.receive", "text": '{"name": "ali"}'}
    )
    try:
        assert await x.receive_json("name") == "ali"
    finally:
        reset_websocket_message(token)

    token = set_websocket_message({"type": "websocket.receive", "text": "hi"})
    try:
        assert await x.receive_text() == "hi"
    finally:
        reset_websocket_message(token)

    token = set_websocket_message(
        {"type": "websocket.receive", "bytes": b"\x01"}
    )
    try:
        assert await x.receive_bytes() == b"\x01"
    finally:
        reset_websocket_message(token)


@pytest.mark.asyncio
async def test_classic_websocket_user_connections_and_url(ws_context):
    x = WebSocket("/tmp/main.py")
    assert x.USER("u1") is x
    assert x.user_id == "u1"
    assert x.connections.get("u1") is ws_context
    assert await x.send_to("u1", {"to": "u1"}) is True
    assert await x.broadcast({"all": True}) == 1
    assert x.url("/static/x.js") == "/static/x.js"


def test_vsocket_builds_vapi_response(ws_context):
    x = Vsocket("/tmp/main.py")
    x.p("hello")
    result = x.RESPONSE(status_message="ok", user_id=7)

    assert result["status_message"] == "ok"
    assert result["user_id"] == 7
    assert "<p>hello</p>" in result["view"]
    assert "QE_links_header" in result
