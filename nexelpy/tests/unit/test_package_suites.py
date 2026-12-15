"""Run the package-local test suites from inside the main ``tests`` tree.

Some suites live next to the code they cover (``ntg/tests`` and
``criptyle/quickdesign/tests``). The CI job only collects the top-level
``tests`` directory, so without this module those suites never run and their
modules are reported as uncovered.

This module loads each package-local test module by file path and re-exports
its tests under unique names so ``pytest tests`` collects and runs them. It
does not import or modify any source module; it only re-exports tests.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SUITE_DIRS = (
    _ROOT / "ntg" / "tests",
    _ROOT / "criptyle" / "quickdesign" / "tests",
)


def _load(path: Path):
    name = f"_package_suite_{path.parent.parent.name}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


for _suite_dir in _SUITE_DIRS:
    if not _suite_dir.is_dir():
        continue
    for _path in sorted(_suite_dir.glob("test_*.py")):
        _module = _load(_path)
        _tag = f"{_suite_dir.parent.name}_{_path.stem}"
        for _attr, _obj in list(vars(_module).items()):
            if _attr.startswith("test_") and callable(_obj):
                globals()[f"test_{_tag}_{_attr}"] = _obj
            elif isinstance(_obj, type) and issubclass(_obj, unittest.TestCase):
                globals()[f"{_tag}_{_attr}"] = _obj
