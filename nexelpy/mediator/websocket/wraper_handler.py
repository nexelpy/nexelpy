import logging

from starlette.websockets import WebSocketDisconnect

from .connections import get_connection_manager
from ..request_proxy.request_object import (
    reset_websocket,
    reset_websocket_message,
    set_websocket,
    set_websocket_message,
)

logger = logging.getLogger("nexelpy.websocket")


async def _send_result(websocket, result) -> None:
    if isinstance(result, bytes):
        await websocket.send_bytes(result)
    elif isinstance(result, str):
        await websocket.send_text(result)
    else:
        await websocket.send_json(result)


def websocket_wraper_handler(handler):
    async def endpoint(websocket):
        token = set_websocket(websocket)
        manager = get_connection_manager(websocket.app)
        try:
            await websocket.accept()
            while True:
                try:
                    message = await websocket.receive()
                except WebSocketDisconnect:
                    break

                if message.get("type") == "websocket.disconnect":
                    break

                message_token = set_websocket_message(message)
                try:
                    result = await handler()
                except WebSocketDisconnect:
                    break
                except Exception as error:
                    mainapp = websocket.scope.get("app")
                    is_local = getattr(mainapp, "is_local", False)
                    if not is_local:
                        logger.exception("Unhandled exception in websocket handler")
                    try:
                        await websocket.send_json({"error": str(error)})
                    except Exception:
                        pass
                    break
                finally:
                    reset_websocket_message(message_token)

                if result is not None:
                    await _send_result(websocket, result)
        except WebSocketDisconnect:
            pass
        finally:
            manager.remove_socket(websocket)
            reset_websocket(token)

    return endpoint
