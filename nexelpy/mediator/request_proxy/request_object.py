from contextvars import ContextVar
from starlette.requests import Request as R
from typing import Any, Optional

_request_var: ContextVar[Optional[R]] = ContextVar("request", default=None)
_websocket_var: ContextVar[Optional[Any]] = ContextVar("websocket", default=None)
_websocket_message_var: ContextVar[Optional[dict]] = ContextVar(
    "websocket_message", default=None
)


def set_request(request: R):
    return _request_var.set(request)


def get_request() -> R:
    request = _request_var.get()
    if request is None:
        raise RuntimeError(
            "Request context is not initialized. "
            "Make sure the middleware is properly configured.")
    return request


def reset_request(token):
    _request_var.reset(token)


def set_websocket(websocket):
    return _websocket_var.set(websocket)


def get_websocket():
    websocket = _websocket_var.get()
    if websocket is None:
        raise RuntimeError(
            "WebSocket context is not initialized. "
            "Make sure the websocket handler is properly configured."
        )
    return websocket


def reset_websocket(token):
    _websocket_var.reset(token)


def set_websocket_message(message: dict):
    return _websocket_message_var.set(message)


def get_websocket_message():
    message = _websocket_message_var.get()
    if message is None:
        raise RuntimeError("No websocket message is available in the current context.")
    return message


def reset_websocket_message(token):
    _websocket_message_var.reset(token)


def get_connection():
    request = _request_var.get()
    if request is not None:
        return request
    websocket = _websocket_var.get()
    if websocket is not None:
        return websocket
    raise RuntimeError(
        "Connection context is not initialized. "
        "Make sure the handler is properly configured."
    )
