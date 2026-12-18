from nexelpy.mediator.mainAppHelper.sitemap import SiteMap, collect_sitemap_entries


def test_collect_sitemap_entries():
    routes = [
        {"path": "/", "sitemap": True},
        {"path": "/about", "sitemap": {"lastmod": "2026-12-17"}},
        {"path": "/hidden", "sitemap": False},
        {"path": "/none"},
    ]

    entries = collect_sitemap_entries(routes)

    assert entries == [
        {"path": "/", "meta": {}},
        {"path": "/about", "meta": {"lastmod": "2026-12-17"}},
    ]


def test_sitemap_build_and_write(tmp_path):
    entries = [
        {"path": "/", "meta": {}},
        {"path": "/blog/websocket-guide", "meta": {"lastmod": "2026-12-17"}},
    ]
    out = tmp_path / "sitemap.xml"

    SiteMap(entries, domain="https://example.com/", output_file=out).write()

    xml = out.read_text(encoding="utf-8")
    assert '<?xml version="1.0" encoding="UTF-8"?>' in xml
    assert '<loc>https://example.com/</loc>' in xml
    assert '<loc>https://example.com/blog/websocket-guide</loc>' in xml
    assert "<lastmod>2026-12-17</lastmod>" in xml


def test_sitemap_no_entries_does_not_write(tmp_path):
    out = tmp_path / "sitemap.xml"

    assert SiteMap([], domain="https://example.com", output_file=out).write() is None
    assert not out.exists()
