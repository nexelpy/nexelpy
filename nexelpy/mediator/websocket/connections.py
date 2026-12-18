from typing import Any


class WebSocketConnections:
    def __init__(self):
        self._connections: dict[Any, Any] = {}
        self._socket_users: dict[int, Any] = {}

    def add(self, user_id, websocket) -> None:
        previous = self._connections.get(user_id)
        if previous is not None and previous is not websocket:
            self._socket_users.pop(id(previous), None)
        previous_user = self._socket_users.get(id(websocket))
        if previous_user is not None and previous_user != user_id:
            self._connections.pop(previous_user, None)
        self._connections[user_id] = websocket
        self._socket_users[id(websocket)] = user_id

    def remove(self, user_id, websocket=None) -> None:
        current = self._connections.get(user_id)
        if current is None:
            return
        if websocket is not None and current is not websocket:
            return
        self._connections.pop(user_id, None)
        self._socket_users.pop(id(current), None)

    def remove_socket(self, websocket) -> None:
        user_id = self._socket_users.pop(id(websocket), None)
        if user_id is not None and self._connections.get(user_id) is websocket:
            self._connections.pop(user_id, None)

    def get(self, user_id):
        return self._connections.get(user_id)

    def all(self) -> dict:
        return dict(self._connections)

    async def send_to(self, user_id, data) -> bool:
        websocket = self.get(user_id)
        if websocket is None:
            return False
        await websocket.send_json(data)
        return True

    async def broadcast(self, data, exclude=None) -> int:
        sent = 0
        excluded = set()
        if exclude is not None:
            if isinstance(exclude, (list, tuple, set)):
                excluded = set(exclude)
            else:
                excluded = {exclude}
        for user_id, websocket in list(self._connections.items()):
            if user_id in excluded:
                continue
            try:
                await websocket.send_json(data)
                sent += 1
            except Exception:
                continue
        return sent


def get_connection_manager(app) -> WebSocketConnections:
    manager = getattr(app, "websocket_connections", None)
    if isinstance(manager, WebSocketConnections):
        return manager
    manager = WebSocketConnections()
    try:
        setattr(app, "websocket_connections", manager)
    except Exception:
        pass
    return manager
