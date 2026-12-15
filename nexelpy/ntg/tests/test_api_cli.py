import runpy

import pytest

from ntg import api, cli
from ntg.errors import NtgBuildError, NtgError


def test_errors_format_with_column():
    error = NtgError("boom", path="a.ntg", line=3, column=7)
    assert str(error) == "a.ntg:3:7: boom"


def test_errors_format_path_only():
    assert str(NtgError("boom", path="a.ntg")) == "a.ntg: boom"
    assert str(NtgError("boom")) == "boom"


def test_output_path_for():
    assert api.output_path_for("views/page.ntg") == api.Path("views/page.py")


def test_build_source_writes_css(tmp_path):
    source = tmp_path / "page.ntg"
    source.write_text("code/py: print(1)\n", encoding="utf-8")
    generated = api.build_source(
        source.read_text(encoding="utf-8"), path=source
    )
    assert 'href=x.url("./ntg.css")' in generated
    assert (tmp_path / "ntg.css").exists()


def test_build_source_without_highlight_skips_css(tmp_path):
    source = tmp_path / "page.ntg"
    generated = api.build_source("p: hi\n", path=source)
    assert 'href=x.url' not in generated
    assert not (tmp_path / "ntg.css").exists()


def test_build_source_without_path_uses_render():
    generated = api.build_source("p: hi\n")
    assert "async def render():" in generated


def test_build_file_default_output(tmp_path):
    source = tmp_path / "page.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    target = api.build_file(source)
    assert target == tmp_path / "page.py"
    assert target.exists()


def test_build_file_custom_output(tmp_path):
    source = tmp_path / "page.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    out = tmp_path / "custom.py"
    assert api.build_file(source, output=out) == out
    assert out.exists()


def test_build_file_missing_raises(tmp_path):
    with pytest.raises(NtgBuildError):
        api.build_file(tmp_path / "nope.ntg")


def test_cli_no_command_prints_help(capsys):
    assert cli.main([]) == 2
    assert "usage" in capsys.readouterr().out.lower()


def test_cli_build_auto_inserts_command(tmp_path, capsys):
    source = tmp_path / "page.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    assert cli.main([str(source)]) == 0
    assert (tmp_path / "page.py").exists()
    assert "built" in capsys.readouterr().out


def test_cli_build_stdout(tmp_path, capsys):
    source = tmp_path / "page.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    assert cli.main(["build", str(source), "--stdout"]) == 0
    out = capsys.readouterr().out
    assert 'x.p("hi")' in out
    assert not (tmp_path / "page.py").exists()


def test_cli_build_output_option(tmp_path):
    source = tmp_path / "page.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    out = tmp_path / "out.py"
    assert cli.main(["build", str(source), "-o", str(out)]) == 0
    assert out.exists()


def test_cli_reports_error(tmp_path, capsys):
    source = tmp_path / "bad-name.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    assert cli.main(["build", str(source)]) == 1
    assert "ntg: error:" in capsys.readouterr().err


def test_main_module_runs(monkeypatch, tmp_path):
    source = tmp_path / "page.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["ntg", "build", str(source)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("ntg", run_name="__main__")
    assert exc.value.code == 0


def test_cli_module_entrypoint(monkeypatch, tmp_path):
    import sys

    source = tmp_path / "page.ntg"
    source.write_text("p: hi\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["ntg", "build", str(source)])
    saved = sys.modules.pop("ntg.cli", None)
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("ntg.cli", run_name="__main__")
    if saved is not None:
        sys.modules["ntg.cli"] = saved
    assert exc.value.code == 0
