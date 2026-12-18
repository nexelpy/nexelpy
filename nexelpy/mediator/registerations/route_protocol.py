WEBSOCKET_METHOD = "WEBSOCKET"


def normalize_methods(methods) -> list[str]:
    if methods is None:
        return ["GET"]
    if isinstance(methods, str):
        raw = [methods]
    else:
        raw = list(methods)
    if not raw:
        return ["GET"]
    return [str(method).upper() for method in raw]


def validate_methods(methods):
    normalized = normalize_methods(methods)
    if WEBSOCKET_METHOD in normalized and len(normalized) > 1:
        return False, "websocket route cannot be combined with HTTP methods"
    return True, normalized


def protocol_for_methods(methods) -> str:
    normalized = normalize_methods(methods)
    return "websocket" if WEBSOCKET_METHOD in normalized else "http"
