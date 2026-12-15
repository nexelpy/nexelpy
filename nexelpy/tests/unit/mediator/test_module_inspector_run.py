import pytest
from pathlib import Path
from nexelpy.mediator.registerations.moduleInspector import ModuleInspector


def _write_file(tmp_path, name, content):
    file_path = tmp_path / name
    file_path.write_text(content, encoding="utf-8")
    return file_path


def test_inspector_detects_run_module(tmp_path):
    main = tmp_path / "main.py"
    main.touch()
    
    _write_file(
        tmp_path,
        "run_module.py",
        "from nexelpy import Run\n\n@Run('before')\ndef my_hook():\n    pass\n"
    )

    inspector = ModuleInspector(main, ["run_module"])
    result = inspector.run()

    assert "run_module" in result["run_modules"]
    assert "run_module" in result["before_modules"]
    assert result["after_modules"] == []
    assert result["route_modules"] == []
    assert result["middleware_modules"] == []


def test_inspector_ignores_unrelated_decorators(tmp_path):
    main = tmp_path / "main.py"
    main.touch()
    
    _write_file(
        tmp_path,
        "fake_module.py",
        "from something import Run\n\n@Run('before')\ndef my_hook():\n    pass\n"
    )


    inspector = ModuleInspector(main, ["fake_module"])
    result = inspector.run()

    assert "fake_module" in result["run_modules"]


def test_inspector_detects_mixed_module(tmp_path):

    main = tmp_path / "main.py"
    main.touch()
    
    _write_file(
        tmp_path,
        "mixed.py",
        "from nexelpy import Route, Run\n\n"
        "@Route('/x')\nasync def h(): pass\n\n"
        "@Run('after')\ndef hook(): pass\n"
    )

    inspector = ModuleInspector(main, ["mixed"])
    result = inspector.run()

    assert "mixed" in result["run_modules"]
    assert "mixed" in result["route_modules"]
    assert "mixed" in result["after_modules"]
    assert "mixed" not in result["before_modules"]


def test_inspector_splits_before_and_after(tmp_path):
    main = tmp_path / "main.py"
    main.touch()

    _write_file(
        tmp_path,
        "hooks.py",
        "from nexelpy import Run\n\n"
        "@Run('before')\ndef a(): pass\n\n"
        "@Run('after')\ndef b(): pass\n",
    )

    result = ModuleInspector(main, ["hooks"]).run()

    assert "hooks" in result["before_modules"]
    assert "hooks" in result["after_modules"]


def test_inspector_non_literal_run_defaults_to_before(tmp_path):
    main = tmp_path / "main.py"
    main.touch()

    _write_file(
        tmp_path,
        "dynamic.py",
        "from nexelpy import Run\n\nWHEN = 'after'\n\n"
        "@Run(WHEN)\ndef hook(): pass\n",
    )

    result = ModuleInspector(main, ["dynamic"]).run()

    assert "dynamic" in result["before_modules"]
    assert "dynamic" not in result["after_modules"]
