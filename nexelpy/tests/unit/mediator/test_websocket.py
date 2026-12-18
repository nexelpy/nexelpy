import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from starlette.datastructures import State, URL
from starlette.websockets import WebSocketDisconnect

from nexelpy.mediator.mainAppHelper.routes import add_manual_route, register_root_list
from nexelpy.mediator.registerations.decorators import Route
from nexelpy.mediator.registerations.registry import RouteRegistry
from nexelpy.mediator.request_proxy.request_object import (
    get_connection,
    get_websocket,
    get_websocket_message,
    reset_websocket,
    reset_websocket_message,
    set_websocket,
    set_websocket_message,
)
from nexelpy.mediator.request_proxy.websocketProxy import websocket_request
from nexelpy.mediator.websocket.connections import (
    WebSocketConnections,
    get_connection_manager,
)
from nexelpy.mediator.websocket.wraper_handler import websocket_wraper_handler


class FakeWebSocket:
    def __init__(self, messages=None, app=None):
        self.app = app or SimpleNamespace(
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
        self.accepted = False
        self.sent = []
        self.closed = None
        self._messages = list(messages or [])

    async def accept(self):
        self.accepted = True

    async def receive(self):
        if not self._messages:
            return {"type": "websocket.disconnect", "code": 1000}
        return self._messages.pop(0)

    async def send_json(self, data):
        self.sent.append(("json", data))

    async def send_text(self, text):
        self.sent.append(("text", text))

    async def send_bytes(self, data):
        self.sent.append(("bytes", data))

    async def close(self, code=1000, reason=""):
        self.closed = (code, reason)


@pytest.fixture(autouse=True)
def clear_registry():
    RouteRegistry().clear()
    yield
    RouteRegistry().clear()


def _message(data):
    return {"type": "websocket.receive", "text": data}


@pytest.mark.asyncio
async def test_websocket_wrapper_runs_handler_per_message_and_cleans_up():
    messages = [_message('{"n": 1}'), _message('{"n": 2}')]
    ws = FakeWebSocket(messages=messages)
    calls = []

    async def handler():
        from nexelpy import WebSocket

        x = WebSocket("/tmp/main.py")
        data = await x.REQUEST.payload("JSON")
        x.USER("user-1")
        calls.append(data)
        return x.RESPONSE_json(echo=data)

    await websocket_wraper_handler(handler)(ws)

    assert ws.accepted is True
    assert calls == [{"n": 1}, {"n": 2}]
    assert ws.sent == [
        ("json", {"echo": {"n": 1}}),
        ("json", {"echo": {"n": 2}}),
    ]
    assert ws.app.websocket_connections.all() == {}


@pytest.mark.asyncio
async def test_websocket_wrapper_sends_text_and_bytes_results():
    ws = FakeWebSocket(messages=[_message("a"), _message("b")])

    async def handler():
        from nexelpy import WebSocket

        x = WebSocket("/tmp/main.py")
        data = await x.REQUEST.payload("TEXT")
        if data == "a":
            return x.RESPONSE_text("text-result")
        return x.RESPONSE_bytes(b"bytes-result")

    await websocket_wraper_handler(handler)(ws)
    assert ws.sent == [("text", "text-result"), ("bytes", b"bytes-result")]


@pytest.mark.asyncio
async def test_websocket_wrapper_handles_disconnect_and_handler_errors():
    ws = FakeWebSocket(messages=[_message('{"x": 1}')])

    async def handler():
        raise RuntimeError("boom")

    await websocket_wraper_handler(handler)(ws)
    assert ws.sent == [("json", {"error": "boom"})]


@pytest.mark.asyncio
async def test_websocket_wrapper_swallows_disconnect_raised_by_handler():
    ws = FakeWebSocket(messages=[_message('{"x": 1}')])

    async def handler():
        raise WebSocketDisconnect()

    await websocket_wraper_handler(handler)(ws)
    assert ws.sent == []


@pytest.mark.asyncio
async def test_websocket_wrapper_swallows_disconnect_from_receive_and_accept():
    class ReceiveDisconnect(FakeWebSocket):
        async def receive(self):
            raise WebSocketDisconnect()

    ws = ReceiveDisconnect()
    await websocket_wraper_handler(lambda: None)(ws)
    assert ws.accepted is True

    class AcceptDisconnect(FakeWebSocket):
        async def accept(self):
            raise WebSocketDisconnect()

    ws2 = AcceptDisconnect()
    await websocket_wraper_handler(lambda: None)(ws2)
    assert ws2.sent == []


@pytest.mark.asyncio
async def test_websocket_wrapper_ignores_error_send_failure():
    class SendFails(FakeWebSocket):
        async def send_json(self, data):
            raise RuntimeError("closed")

    ws = SendFails(messages=[_message("x")])

    async def handler():
        raise ValueError("boom")

    await websocket_wraper_handler(handler)(ws)


@pytest.mark.asyncio
async def test_websocket_request_proxy_payload_variants_and_scope():
    ws = FakeWebSocket()
    ws.query_params = {"q": "1"}
    ws.headers = {"x-test": "yes"}
    ws.cookies = {"session": "abc"}
    ws.path_params = {"room": "r1"}
    token = set_websocket(ws)
    try:
        assert await websocket_request.args("q") == "1"
        assert await websocket_request.headers("x-test") == "yes"
        assert await websocket_request.cookies("session") == "abc"
        assert await websocket_request.path_params("room") == "r1"
        assert await websocket_request.method() == "WEBSOCKET"
        assert await websocket_request.app() is ws.app
        assert websocket_request._scope is ws.scope
        assert await websocket_request.scope("type") == "websocket"
        assert await websocket_request.url() == ws.url
        assert await websocket_request.client() is None
        assert await websocket_request.state("missing") is None
        websocket_request.set_state(flag=True)
        assert await websocket_request.state("flag") is True

        msg_token = set_websocket_message(_message('{"a": 1, "b": 2}'))
        try:
            assert await websocket_request.payload("JSON", "a") == 1
            assert await websocket_request.payload("JSON", "a", "b") == [1, 2]
            assert await websocket_request.json("b") == 2
            assert await websocket_request.payload() == {"a": 1, "b": 2}
        finally:
            reset_websocket_message(msg_token)

        msg_token = set_websocket_message(
            {"type": "websocket.receive", "bytes": b'{"a": 3}'}
        )
        try:
            assert await websocket_request.payload("JSON", "a") == 3
            assert await websocket_request.payload("TEXT") == '{"a": 3}'
        finally:
            reset_websocket_message(msg_token)

        msg_token = set_websocket_message(_message("text-bytes"))
        try:
            assert await websocket_request.payload("BYTES") == b"text-bytes"
            assert await websocket_request.bytes() == b"text-bytes"
        finally:
            reset_websocket_message(msg_token)

        msg_token = set_websocket_message({"type": "websocket.receive"})
        try:
            assert await websocket_request.payload("JSON") is None
            assert await websocket_request.payload("TEXT") is None
            assert await websocket_request.payload("BYTES") is None
        finally:
            reset_websocket_message(msg_token)

        msg_token = set_websocket_message(_message("plain"))
        try:
            assert await websocket_request.payload("TEXT") == "plain"
            assert await websocket_request.text() == "plain"
            assert await websocket_request.payload("BYTES") == b"plain"
            assert await websocket_request.payload() == "plain"
        finally:
            reset_websocket_message(msg_token)

        msg_token = set_websocket_message(
            {"type": "websocket.receive", "bytes": b"\x01\x02"}
        )
        try:
            assert await websocket_request.payload("BYTES") == b"\x01\x02"
            assert await websocket_request.payload() == b"\x01\x02"
        finally:
            reset_websocket_message(msg_token)
    finally:
        reset_websocket(token)


@pytest.mark.asyncio
async def test_websocket_request_proxy_unsupported_payload():
    ws = FakeWebSocket()
    token = set_websocket(ws)
    msg_token = set_websocket_message(_message("x"))
    try:
        with pytest.raises(ValueError, match="unsupported payload method"):
            await websocket_request.payload("XML")
    finally:
        reset_websocket_message(msg_token)
        reset_websocket(token)


def test_websocket_context_errors_outside_context():
    with pytest.raises(RuntimeError, match="WebSocket context"):
        get_websocket()
    with pytest.raises(RuntimeError, match="Connection context"):
        get_connection()
    with pytest.raises(RuntimeError, match="No websocket message"):
        get_websocket_message()


@pytest.mark.asyncio
async def test_connection_manager_add_get_send_broadcast_remove():
    manager = WebSocketConnections()
    ws1 = FakeWebSocket()
    ws2 = FakeWebSocket()

    manager.add("u1", ws1)
    manager.add("u2", ws2)
    assert manager.get("u1") is ws1
    assert set(manager.all()) == {"u1", "u2"}

    assert await manager.send_to("u1", {"a": 1}) is True
    assert await manager.send_to("missing", {"a": 1}) is False
    assert await manager.broadcast({"b": 2}, exclude="u1") == 1

    manager.remove("u1", ws2)
    assert manager.get("u1") is ws1
    manager.add("u1", ws2)
    assert manager.get("u1") is ws2
    manager.remove("missing")
    manager.remove("u1", ws1)
    assert manager.get("u1") is ws2
    manager.remove("u1", ws2)
    assert manager.get("u1") is None

    manager.remove_socket(ws2)
    assert manager.all() == {}


@pytest.mark.asyncio
async def test_connection_manager_broadcast_handles_exclude_list_and_failures():
    class BrokenWS(FakeWebSocket):
        async def send_json(self, data):
            raise RuntimeError("broken")

    manager = WebSocketConnections()
    ok = FakeWebSocket()
    broken = BrokenWS()
    manager.add("ok", ok)
    manager.add("broken", broken)
    manager.add("skip", FakeWebSocket())

    sent = await manager.broadcast({"x": 1}, exclude=["skip"])
    assert sent == 1
    assert ok.sent == [("json", {"x": 1})]


def test_get_connection_manager_creates_per_app():
    app = SimpleNamespace()
    first = get_connection_manager(app)
    second = get_connection_manager(app)
    assert first is second
    assert app.websocket_connections is first


def test_get_connection_manager_handles_readonly_app():
    class ReadOnly:
        __slots__ = ()

    manager = get_connection_manager(ReadOnly())
    assert isinstance(manager, WebSocketConnections)


def test_route_decorator_accepts_websocket_string_and_registers_protocol():
    @Route("/chat", methods="websocket")
    async def chat():
        pass

    route = RouteRegistry().find_by_path("/chat", protocol="websocket")
    assert route is not None
    assert route["methods"] == ["WEBSOCKET"]
    assert route["protocol"] == "websocket"


def test_route_decorator_rejects_mixed_websocket_and_http(capsys):
    with pytest.raises(SystemExit) as exc_info:
        @Route("/bad", methods=["GET", "websocket"])
        async def bad():
            pass
    assert exc_info.value.code == 1
    assert "cannot be combined" in capsys.readouterr().out


def test_http_and_websocket_routes_can_share_path():
    @Route("/shared")
    async def http_handler():
        pass

    @Route("/shared", methods="websocket")
    async def ws_handler():
        pass

    assert RouteRegistry().find_by_path("/shared", protocol="http")["handler"] is http_handler
    assert RouteRegistry().find_by_path("/shared", protocol="websocket")["handler"] is ws_handler


def test_register_root_list_registers_websocket_route():
    app = MagicMock()
    app.routes = []

    async def handler():
        pass

    with patch(
        "nexelpy.mediator.mainAppHelper.routes.websocket_wraper_handler"
    ) as mock_wrap:
        mock_wrap.return_value = "ws-wrapped"
        register_root_list(
            app,
            [{
                "path": "/ws",
                "handler": handler,
                "methods": ["WEBSOCKET"],
                "protocol": "websocket",
            }],
        )
    app.router.add_websocket_route.assert_called_once_with("/ws", "ws-wrapped")


def test_add_manual_route_registers_websocket_and_skips_return_warning():
    app = MagicMock()
    app.routes = []
    app.manual_routes = []

    async def handler():
        pass

    with patch(
        "nexelpy.mediator.mainAppHelper.routes.websocket_wraper_handler"
    ) as mock_wrap, patch(
        "nexelpy.mediator.mainAppHelper.routes.warn_if_handler_returns_none"
    ) as mock_warn:
        mock_wrap.return_value = "ws-wrapped"
        add_manual_route(app, route="/ws", methods="websocket", func=handler)

    app.router.add_websocket_route.assert_called_once_with("/ws", "ws-wrapped")
    mock_warn.assert_not_called()
    assert app.manual_routes[-1]["protocol"] == "websocket"
    assert app.manual_routes[-1]["methods"] == ["WEBSOCKET"]
