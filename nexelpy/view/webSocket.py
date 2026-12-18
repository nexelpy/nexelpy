from ..mediator.headerBuilder.headerBuilder import HeaderBuilder
from ..mediator.request_proxy.request_object import get_websocket
from ..mediator.request_proxy.websocketProxy import websocket_request
from ..mediator.websocket.connections import get_connection_manager
from .pathBuilder import PathBuilder


class WebSocket:
    def __init__(self, file=None):
        self._init_socket_state(file=file)

    def _init_socket_state(self, file=None):
        self._ws = get_websocket()
        self.REQUEST = websocket_request
        self.Headers = HeaderBuilder()
        self._PathBuilder = PathBuilder(
            file_path=file,
            root=self._ws.app.root_Path,
        )
        self._connections = get_connection_manager(self._ws.app)
        self.user_id = None

    def USER(self, user_id):
        self.user_id = user_id
        self._connections.add(user_id, self._ws)
        return self

    @property
    def connections(self):
        return self._connections

    def url(self, url):
        return self._PathBuilder.url(url=url)

    async def send_json(self, data):
        await self._ws.send_json(data)

    async def send_text(self, text):
        await self._ws.send_text(text)

    async def send_bytes(self, data):
        await self._ws.send_bytes(data)

    async def send(self, data):
        if isinstance(data, bytes):
            await self.send_bytes(data)
        elif isinstance(data, str):
            await self.send_text(data)
        else:
            await self.send_json(data)

    async def close(self, code: int = 1000, reason: str = ""):
        await self._ws.close(code=code, reason=reason)

    async def receive_json(self, *keys):
        return await self.REQUEST.payload("JSON", *keys)

    async def receive_text(self, *keys):
        return await self.REQUEST.payload("TEXT", *keys)

    async def receive_bytes(self, *keys):
        return await self.REQUEST.payload("BYTES", *keys)

    async def send_to(self, user_id, data):
        return await self._connections.send_to(user_id, data)

    async def broadcast(self, data, exclude=None):
        return await self._connections.broadcast(data, exclude=exclude)

    def RESPONSE_json(self, **data):
        return data

    def RESPONSE_text(self, text):
        return text

    def RESPONSE_bytes(self, data):
        return data

    def RESPONSE(self, data):
        return data
