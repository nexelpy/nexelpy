import pytest
from nexelpy.mediator.registerations.url_checker import UrlChecker

def test_url_valid():
    ok, path = UrlChecker.check("/users", "")
    assert ok is True
    assert path == "/users"

def test_url_valid_with_prefix():
    ok, path = UrlChecker.check("/profile", "/api")
    assert ok is True
    assert path == "/api/profile"

def test_url_missing_leading_slash():
    ok, msg = UrlChecker.check("users", "")
    assert ok is False
    assert "must start with '/'" in msg

def test_url_prefix_ends_with_slash():
    ok, msg = UrlChecker.check("/profile", "/api/")
    assert ok is False
    assert "must not end with '/'" in msg

def test_url_double_slash():
    ok, msg = UrlChecker.check("//users", "")
    assert ok is False
    assert "double slash" in msg

def test_url_valid_with_list_prefix():
    ok, path = UrlChecker.check("/index", ["/docs", "/fa"])
    assert ok is True
    assert path == "/docs/fa/index"

def test_url_list_prefix_invalid_item():
    ok, msg = UrlChecker.check("/index", ["/docs", 123])
    assert ok is False
    assert "prefix items must be strings" in msg

def test_url_prefix_wrong_type():
    ok, msg = UrlChecker.check("/index", 123)
    assert ok is False
    assert "prefix must be a string or a list of strings" in msg
