import pytest

from ntg.css import parse_colors
from ntg.errors import NtgBuildError
from ntg.plugin import NTG


def test_colors_words_must_be_list():
    with pytest.raises(NtgBuildError):
        parse_colors({"c:#fff": "not a list"})


def test_verbose_prints_built_and_errors(tmp_path, capsys):
    (tmp_path / "good.ntg").write_text("p: ok\n", encoding="utf-8")
    (tmp_path / "bad-name.ntg").write_text("p: x\n", encoding="utf-8")

    NTG(tmp_path / "main.py")

    captured = capsys.readouterr()
    assert "NexelPy NTG" in captured.out
    assert "files with ntg" in captured.out
    assert "nexelpy NTG Error" in captured.err
    assert "type:" in captured.err
    assert "message:" in captured.err


def test_syntax_error_reports_line_and_precise_message(tmp_path, capsys):
    (tmp_path / "page.ntg").write_text(
        'div:(Class="x)\n', encoding="utf-8"
    )

    NTG(tmp_path / "main.py")

    err = capsys.readouterr().err
    assert "linenumber:" in err
    assert "unterminated string" in err


def test_strict_raises_first_error(tmp_path):
    (tmp_path / "bad-name.ntg").write_text("p: x\n", encoding="utf-8")
    with pytest.raises(NtgBuildError):
        NTG(tmp_path / "main.py", strict=True, verbose=False)


def test_results_and_repr(tmp_path):
    (tmp_path / "a.ntg").write_text("p: hi\n", encoding="utf-8")
    plugin = NTG(tmp_path / "main.py", verbose=False)
    results = plugin.results
    assert results["root"] == tmp_path
    assert results["built"] == [tmp_path / "a.py"]
    assert "NTG(root=" in repr(plugin)
    assert "built=1" in repr(plugin)


def test_oserror_is_reported(tmp_path, monkeypatch):
    (tmp_path / "a.ntg").write_text("p: hi\n", encoding="utf-8")

    def boom(self, path, css_path=None):
        raise OSError("disk full")

    monkeypatch.setattr(NTG, "compile", boom)
    plugin = NTG(tmp_path / "main.py", verbose=True)
    assert len(plugin.errors) == 1
    assert isinstance(plugin.errors[0][1], OSError)
