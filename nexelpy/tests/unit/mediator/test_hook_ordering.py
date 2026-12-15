import importlib
import sys

import pytest

from nexelpy.mediator.mainAppHelper.hooks import HookRunner
from nexelpy.mediator.registerations.regestrationBuilder import RegistrationBuilder
from nexelpy.mediator.registerations.registry import RouteRegistry
from nexelpy.mediator.registerations.run_decorator import RunRegistry


@pytest.fixture(autouse=True)
def clean_state():
    RouteRegistry().clear()
    RunRegistry().clear()
    yield
    RouteRegistry().clear()
    RunRegistry().clear()


def _write_project(tmp_path):
    (tmp_path / "state.py").write_text("calls = []\n", encoding="utf-8")
    (tmp_path / "hooks.py").write_text(
        "from nexelpy import Run\n"
        "from state import calls\n\n"
        "@Run('before')\n"
        "def build():\n"
        "    calls.append('before')\n",
        encoding="utf-8",
    )
    (tmp_path / "routes.py").write_text(
        "from nexelpy import Route\n"
        "from state import calls\n\n"
        "calls.append('route-import')\n\n"
        "@Route('/x')\n"
        "async def handler():\n"
        "    return 'ok'\n",
        encoding="utf-8",
    )
    main = tmp_path / "main.py"
    main.write_text("", encoding="utf-8")
    return main


def _cleanup_modules():
    for name in ("state", "hooks", "routes"):
        sys.modules.pop(name, None)


def test_before_hook_runs_before_route_import(tmp_path, monkeypatch):
    main = _write_project(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    _cleanup_modules()

    builder = RegistrationBuilder(main)
    inspected = builder.inspect()

    assert "hooks" in inspected["before_modules"]
    assert "routes" in inspected["route_modules"]

    hooks = HookRunner(
        before_modules=inspected["before_modules"],
        after_modules=inspected["after_modules"],
    )
    hooks.run_before()
    registered = builder.register(inspected)

    state = importlib.import_module("state")
    assert state.calls == ["before", "route-import"]
    assert any(item["path"] == "/x" for item in registered["routes"])

    _cleanup_modules()


def test_after_hook_runs_after_route_import(tmp_path, monkeypatch):
    (tmp_path / "state.py").write_text("calls = []\n", encoding="utf-8")
    (tmp_path / "routes.py").write_text(
        "from nexelpy import Route\n"
        "from state import calls\n\n"
        "calls.append('route-import')\n\n"
        "@Route('/y')\n"
        "async def handler():\n"
        "    return 'ok'\n",
        encoding="utf-8",
    )
    (tmp_path / "after.py").write_text(
        "from nexelpy import Run\n"
        "from state import calls\n\n"
        "@Run('after')\n"
        "def finish():\n"
        "    calls.append('after')\n",
        encoding="utf-8",
    )
    main = tmp_path / "main.py"
    main.write_text("", encoding="utf-8")

    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    for name in ("state", "routes", "after"):
        sys.modules.pop(name, None)

    builder = RegistrationBuilder(main)
    inspected = builder.inspect()
    hooks = HookRunner(
        before_modules=inspected["before_modules"],
        after_modules=inspected["after_modules"],
    )
    hooks.run_before()
    builder.register(inspected)
    hooks.run_after()

    state = importlib.import_module("state")
    assert state.calls == ["route-import", "after"]

    for name in ("state", "routes", "after"):
        sys.modules.pop(name, None)
