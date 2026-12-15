import importlib
import sys

import pytest

from nexelpy.mediator.mainAppHelper import hooks as hooks_module
from nexelpy.mediator.mainAppHelper.hooks import HookConflictError, HookRunner
from nexelpy.mediator.registerations.run_decorator import RunRegistry


@pytest.fixture(autouse=True)
def clear_run_registry():
    RunRegistry().clear()
    yield
    RunRegistry().clear()


class _FakeImporter:
    """Stand-in for ModuleRunHasDecorator that registers hooks on import."""

    side_effect = None

    def __init__(self, modules):
        self.modules = list(modules)

    def run(self):
        for module in self.modules:
            side_effect = type(self).side_effect
            if side_effect is not None:
                side_effect(module)


def test_run_before_executes_before_hooks(monkeypatch):
    calls = []
    _FakeImporter.side_effect = lambda module: RunRegistry().register(
        "before", lambda: calls.append(module)
    )
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)

    HookRunner(before_modules=["a", "b"]).run_before()

    assert calls == ["a", "b"]


def test_run_after_executes_after_hooks(monkeypatch):
    calls = []
    _FakeImporter.side_effect = lambda module: RunRegistry().register(
        "after", lambda: calls.append(module)
    )
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)

    HookRunner(after_modules=["x"]).run_after()

    assert calls == ["x"]


def test_async_hook_is_awaited(monkeypatch):
    calls = []

    async def hook():
        calls.append("async")

    _FakeImporter.side_effect = lambda module: RunRegistry().register(
        "before", hook
    )
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)

    HookRunner(before_modules=["m"]).run_before()

    assert calls == ["async"]


def test_empty_lists_do_nothing(monkeypatch):
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)
    HookRunner().run_before()
    HookRunner().run_after()


def test_hook_runner_imports_real_module(tmp_path, monkeypatch):
    name = "ntg_hook_runner_real"
    (tmp_path / f"{name}.py").write_text(
        "from nexelpy import Run\n"
        "calls = []\n\n"
        "@Run('before')\n"
        "def before_hook():\n"
        "    calls.append('before')\n\n"
        "@Run('after')\n"
        "def after_hook():\n"
        "    calls.append('after')\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    sys.modules.pop(name, None)

    runner = HookRunner(before_modules=[name], after_modules=[name])
    runner.run_before()
    runner.run_after()

    module = importlib.import_module(name)
    assert module.calls == ["before", "after"]

    sys.modules.pop(name, None)


def test_before_hook_with_route_raises_conflict(monkeypatch):
    imported = []
    _FakeImporter.side_effect = lambda module: imported.append(module)
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)

    runner = HookRunner(
        before_modules=["shared", "other"],
        route_modules=["shared", "routes"],
    )

    with pytest.raises(HookConflictError) as excinfo:
        runner.run_before()

    assert "shared" in str(excinfo.value)
    assert imported == []


def test_after_hook_with_route_is_allowed(monkeypatch):
    calls = []
    _FakeImporter.side_effect = lambda module: RunRegistry().register(
        "after", lambda: calls.append(module)
    )
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)

    runner = HookRunner(
        after_modules=["shared"],
        route_modules=["shared"],
    )

    runner.run_before()
    runner.run_after()

    assert calls == ["shared"]


def test_before_and_after_in_one_module_is_allowed(monkeypatch):
    calls = []
    seen = set()

    def importer(module):
        if module in seen:
            return
        seen.add(module)
        RunRegistry().register("before", lambda: calls.append("before"))
        RunRegistry().register("after", lambda: calls.append("after"))

    _FakeImporter.side_effect = importer
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)

    runner = HookRunner(
        before_modules=["shared"],
        after_modules=["shared"],
    )

    runner.run_before()
    runner.run_after()

    assert calls == ["before", "after"]


def test_middleware_combinations_are_allowed(monkeypatch):
    imported = []
    _FakeImporter.side_effect = lambda module: imported.append(module)
    monkeypatch.setattr(hooks_module, "ModuleRunHasDecorator", _FakeImporter)

    runner = HookRunner(
        before_modules=["mw_before"],
        after_modules=["mw_after"],
        route_modules=["mw_route"],
        middleware_modules=["mw_before", "mw_after", "mw_route"],
    )

    runner.run_before()
    runner.run_after()
