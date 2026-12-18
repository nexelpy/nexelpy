import json
from typing import Any

from starlette.datastructures import Address, Headers, QueryParams, URL

from .request_object import get_websocket, get_websocket_message


class WebSocketRequestProxy:
    def _get_original_request(self):
        return get_websocket()

    @property
    def _scope(self):
        return self._get_original_request().scope

    def _pick(self, data, *keys):
        if not keys:
            return data
        if len(keys) == 1:
            return data.get(keys[0])
        return [data.get(k) for k in keys]

    async def app(self):
        return self._get_original_request().scope.get("app")

    async def scope(self, *keys):
        return self._pick(self._get_original_request().scope, *keys)

    async def method(self) -> str:
        return "WEBSOCKET"

    async def url(self) -> URL:
        return self._get_original_request().url

    async def headers(self, *keys) -> Headers:
        return self._pick(self._get_original_request().headers, *keys)

    async def client(self) -> Any:
        return self._get_original_request().client

    async def state(self, *keys):
        state_dict = getattr(self._get_original_request().state, "_state", {})
        return self._pick(state_dict, *keys)

    def set_state(self, **kwargs):
        state = self._get_original_request().state
        for key, value in kwargs.items():
            setattr(state, key, value)

    async def args(self, *keys) -> QueryParams:
        return self._pick(dict(self._get_original_request().query_params), *keys)

    async def path_params(self, *keys) -> dict:
        return self._pick(self._get_original_request().path_params, *keys)

    async def cookies(self, *keys) -> dict:
        return self._pick(dict(self._get_original_request().cookies), *keys)

    async def payload(self, method: str | None = None, *keys):
        message = get_websocket_message()
        text = message.get("text")
        data_bytes = message.get("bytes")

        if method is None:
            if text is not None:
                try:
                    data = json.loads(text)
                except (TypeError, ValueError):
                    data = text
            else:
                data = data_bytes
        else:
            method = str(method).upper()
            if method == "JSON":
                if text is not None:
                    data = json.loads(text)
                elif data_bytes is not None:
                    data = json.loads(data_bytes.decode())
                else:
                    data = None
            elif method in ("TEXT", "STRING"):
                if text is not None:
                    data = text
                elif data_bytes is not None:
                    data = data_bytes.decode()
                else:
                    data = None
            elif method in ("BYTES", "BINARY"):
                if data_bytes is not None:
                    data = data_bytes
                elif text is not None:
                    data = text.encode()
                else:
                    data = None
            else:
                raise ValueError(f"unsupported payload method: {method}")

        return self._pick(data, *keys)

    async def json(self, *keys):
        return await self.payload("JSON", *keys)

    async def text(self, *keys):
        return await self.payload("TEXT", *keys)

    async def bytes(self, *keys):
        return await self.payload("BYTES", *keys)


websocket_request = WebSocketRequestProxy()
