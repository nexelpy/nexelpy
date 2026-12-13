from nexelpy.mediator.registerations.return_checker import handler_returns_none


def test_handler_with_value_return_is_ok():
    async def handler():
        return "response"

    assert handler_returns_none(handler) is False


def test_handler_without_return_is_detected():
    async def handler():
        value = 1

    assert handler_returns_none(handler) is True


def test_handler_with_bare_return_is_detected():
    async def handler():
        return

    assert handler_returns_none(handler) is True


def test_handler_with_explicit_none_is_detected():
    async def handler():
        return None

    assert handler_returns_none(handler) is True


def test_handler_with_conditional_none_is_detected():
    async def handler(flag):
        if flag:
            return "response"
        return None

    assert handler_returns_none(handler) is True


def test_handler_with_all_paths_returning_value_is_ok():
    async def handler(flag):
        if flag:
            return "a"
        return "b"

    assert handler_returns_none(handler) is False


def test_non_function_callable_is_skipped():
    class Handler:
        def __call__(self):
            return "response"

    assert handler_returns_none(Handler()) is False
