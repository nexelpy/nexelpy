from ntg.plugin import NTG


def test_builds_every_ntg_file(tmp_path):
    (tmp_path / "a.ntg").write_text("p: hello\n", encoding="utf-8")
    nested = tmp_path / "pages"
    nested.mkdir()
    (nested / "b.ntg").write_text("h2: title\n", encoding="utf-8")

    plugin = NTG(tmp_path / "main.py", verbose=False)

    assert plugin.root == tmp_path
    assert (tmp_path / "a.py").exists()
    assert (nested / "b.py").exists()
    assert set(plugin.built) == {tmp_path / "a.py", nested / "b.py"}
    assert 'x.p("hello")' in (tmp_path / "a.py").read_text(encoding="utf-8")


def test_scans_only_its_own_directory(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    (app / "a.ntg").write_text("p: a\n", encoding="utf-8")
    (other / "b.ntg").write_text("p: b\n", encoding="utf-8")

    NTG(app / "main.py", verbose=False)

    assert (app / "a.py").exists()
    assert not (other / "b.py").exists()


def test_ignores_ignored_directories(tmp_path):
    ignored = tmp_path / "node_modules"
    ignored.mkdir()
    (ignored / "skip.ntg").write_text("p: no\n", encoding="utf-8")
    (tmp_path / "keep.ntg").write_text("p: yes\n", encoding="utf-8")

    NTG(tmp_path / "main.py", verbose=False)

    assert (tmp_path / "keep.py").exists()
    assert not (ignored / "skip.py").exists()


def test_skips_subdirectory_with_its_own_ntg(tmp_path):
    (tmp_path / "root.ntg").write_text("p: root\n", encoding="utf-8")
    section = tmp_path / "section"
    section.mkdir()
    (section / "main.py").write_text(
        "from nexelpy import NTG\nNTG(__file__)\n", encoding="utf-8"
    )
    (section / "s.ntg").write_text("p: section\n", encoding="utf-8")

    NTG(tmp_path / "main.py", verbose=False)

    assert (tmp_path / "root.py").exists()
    assert not (section / "s.py").exists()


def test_ntg_call_in_comment_does_not_skip(tmp_path):
    section = tmp_path / "section"
    section.mkdir()
    (section / "notes.py").write_text("# NTG(__file__)\n", encoding="utf-8")
    (section / "s.ntg").write_text("p: section\n", encoding="utf-8")

    NTG(tmp_path / "main.py", verbose=False)

    assert (section / "s.py").exists()


def test_reports_errors_without_crashing(tmp_path):
    (tmp_path / "bad-name.ntg").write_text("p: x\n", encoding="utf-8")
    (tmp_path / "good.ntg").write_text("p: ok\n", encoding="utf-8")

    plugin = NTG(tmp_path / "main.py", verbose=False)

    assert len(plugin.errors) == 1
    assert (tmp_path / "good.py").exists()


def test_unchanged_files_are_not_rewritten(tmp_path):
    (tmp_path / "a.ntg").write_text("p: hello\n", encoding="utf-8")

    NTG(tmp_path / "main.py", verbose=False)
    second = NTG(tmp_path / "main.py", verbose=False)

    assert second.built == []
    assert tmp_path / "a.py" in second.unchanged


def test_css_written_next_to_ntg_file_with_relative_href(tmp_path):
    (tmp_path / "a.ntg").write_text("code/py: print(1)\n", encoding="utf-8")

    NTG(
        tmp_path / "main.py",
        colors={"ntg-x:#fff": ["print"]},
        verbose=False,
    )

    css = (tmp_path / "ntg.css").read_text(encoding="utf-8")
    assert ".ntg-x { color: #fff; }" in css
    assert ".ntg-keyword { color: #C586C0; }" in css
    generated = (tmp_path / "a.py").read_text(encoding="utf-8")
    assert 'href=x.url("./ntg.css")' in generated


def test_href_climbs_from_nested_plugin_to_ntg_css(tmp_path):
    nested = tmp_path / "views" / "docs"
    nested.mkdir(parents=True)
    (nested / "page.ntg").write_text("code/py: print(1)\n", encoding="utf-8")

    NTG(tmp_path / "main.py", verbose=False)

    generated = (nested / "page.py").read_text(encoding="utf-8")
    assert 'href=x.url(".../ntg.css")' in generated
