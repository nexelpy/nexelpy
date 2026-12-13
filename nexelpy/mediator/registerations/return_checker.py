import dis
import inspect


def handler_returns_none(func) -> bool:
    """Return True when the handler has a code path that returns None.

    This is a static, registration-time check. It detects the common
    "forgot to return x.Response()" mistake (missing return, bare return,
    or explicit ``return None``) by inspecting the compiled bytecode.
    """
    target = inspect.unwrap(func)
    code = getattr(target, "__code__", None)
    if code is None:
        return False

    instructions = list(dis.get_instructions(code))
    for index, ins in enumerate(instructions):
        if ins.opname == "RETURN_CONST" and ins.argval is None:
            return True
        if (
            ins.opname == "RETURN_VALUE"
            and index > 0
            and instructions[index - 1].opname == "LOAD_CONST"
            and instructions[index - 1].argval is None
        ):
            return True
    return False
