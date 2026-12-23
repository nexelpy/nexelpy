import os
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from nexelpy.mediator.mainAppBuilder import MainAppBuilder
from nexelpy.mediator.registerations.registry import RouteRegistry


@pytest.fixture(autouse=True)
def clear_registry():
    RouteRegistry().clear()
    yield
    RouteRegistry().clear()


@pytest.fixture
def main_file(tmp_path):
    f = tmp_path / "main.py"
    f.write_text("")
    return f


def _user_manual_routes(app):
    return [
        route for route in app.manual_routes
        if not route["path"].startswith("/nexelpy/quickevent")
    ]



def _build(tmp_path, monkeypatch, **kwargs):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".nexelpy").touch()
    
    RouteRegistry().clear()
    
    with patch.object(MainAppBuilder, "_signal_ready"):
        with patch("nexelpy.mediator.mainAppBuilder.setup_middlewares"):
            return MainAppBuilder(file=str(tmp_path / "main.py"), **kwargs)


def test_basic_attributes(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)
    assert app.file == str(tmp_path / "main.py")
    assert app.root_Path == str(tmp_path)
    assert app.AutoRegister_list == []
    assert _user_manual_routes(app) == []
    assert app.Middleware_modules == []


def test_secret_key_from_param(tmp_path, monkeypatch):
    from cryptography.fernet import Fernet

    key = Fernet.generate_key()
    app = _build(tmp_path, monkeypatch, secretKey=key)
    assert app.secretKey == key


def test_secret_key_from_env(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXELPY_SECRET_KEY", "env-key-value")
    app = _build(tmp_path, monkeypatch)
    assert app.secretKey == b"env-key-value"


def test_ignore_watch_dirs_default_empty(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)
    assert app.ignore_watch_dirs == []


def test_ignore_watch_dirs_explicit(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch, ignore_watch_dirs=["build", "dist"])
    assert app.ignore_watch_dirs == ["build", "dist"]


def test_domain_param(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch, domain="https://example.com")
    assert app.domain == "https://example.com"


def test_no_sitemap_file_without_sitemap_routes(tmp_path, monkeypatch):
    _build(tmp_path, monkeypatch, domain="https://example.com")
    assert not (tmp_path / "sitemap.xml").exists()


def test_signal_ready_creates_file(tmp_path, monkeypatch):
    ready_path = tmp_path / "ready.marker"
    monkeypatch.setenv("NEXELPY_READY_FILE", str(ready_path))

    with patch("nexelpy.mediator.mainAppBuilder.setup_middlewares"):
        MainAppBuilder(file=str(tmp_path / "main.py"))

    assert ready_path.exists()


def test_signal_ready_ignores_errors(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXELPY_READY_FILE", "/nonexistent/path/ready.marker")
    app = _build(tmp_path, monkeypatch)
    app._signal_ready()  # must not raise


def test_route_decorator_adds_manual_route(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)

    @app.route("/x")
    async def handler():
        return "ok"

    routes = _user_manual_routes(app)
    assert len(routes) == 1
    assert routes[0]["path"] == "/x"
    assert routes[0]["methods"] == ["GET"]


def test_route_decorator_with_methods(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)

    @app.route("/y", methods=["GET", "POST"])
    async def handler():
        return "ok"

    assert _user_manual_routes(app)[0]["methods"] == ["GET", "POST"]


def test_route_decorator_with_prefix(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)

    @app.route("/users", prefix="/api")
    async def handler():
        return "ok"

    assert _user_manual_routes(app)[0]["path"] == "/api/users"


def test_route_decorator_with_list_prefix(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)

    @app.route("/index", prefix=["/docs", "/fa"])
    async def handler():
        return "ok"

    assert _user_manual_routes(app)[0]["path"] == "/docs/fa/index"


def test_route_decorator_sitemap_creates_file(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch, domain="https://example.com")

    @app.route("/about", sitemap={"lastmod": "2026-12-17"})
    async def handler():
        return "ok"

    sitemap_file = tmp_path / "sitemap.xml"
    assert sitemap_file.exists()
    xml = sitemap_file.read_text(encoding="utf-8")
    assert "<loc>https://example.com/about</loc>" in xml
    assert "<lastmod>2026-12-17</lastmod>" in xml


def test_route_decorator_sync_raises(tmp_path, monkeypatch, capsys):
    app = _build(tmp_path, monkeypatch)

    with pytest.raises(SystemExit) as exc_info:
        @app.route("/bad")
        def handler():
            return "no"
    
    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Handler must be async" in captured.out


def test_route_decorator_returns_function(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)

    async def handler():
        return "ok"

    result = app.route("/z")(handler)
    assert result is handler


def test_multiple_apps_do_not_share_registry(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".nexelpy").touch()

    def make_app():
        with patch.object(MainAppBuilder, "_signal_ready"):
            with patch("nexelpy.mediator.mainAppBuilder.setup_middlewares"):
                return MainAppBuilder(file=str(tmp_path / "main.py"))

    first = make_app()
    second = make_app()

    assert "/nexelpy/quickevent/debug-mode" in [route.path for route in first.routes]
    assert "/nexelpy/quickevent/debug-mode" in [route.path for route in second.routes]
    assert first.manual_routes == []
    assert second.manual_routes == []
    assert RouteRegistry().count() == 0


def test_add_manual_route_method(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)

    async def handler():
        return "ok"

    app.add_manual_route(route="/m", methods=["POST"], func=handler)
    route = _user_manual_routes(app)[0]
    assert route["path"] == "/m"
    assert route["methods"] == ["POST"]


def test_run_sets_local_and_session_flags(tmp_path, monkeypatch):
    app = _build(tmp_path, monkeypatch)
    app.is_local = False
    app.session_secure = True

    with patch("nexelpy.mediator.mainAppBuilder.run_app") as mock_run:
        app.run(host="0.0.0.0", port=9000)
        mock_run.assert_called_once()
        assert app.is_local is True
        assert app.session_secure is False


def test_mount_statics_false(tmp_path, monkeypatch):
    with patch.object(MainAppBuilder, "_signal_ready"):
        with patch("nexelpy.mediator.mainAppBuilder.setup_middlewares"):
            with patch("nexelpy.mediator.mainAppBuilder.setup_statics") as mock_static:
                MainAppBuilder(
                    file=str(tmp_path / "main.py"),
                    mountStatics=False,
                )
                args, kwargs = mock_static.call_args
                assert kwargs.get("mount_statics", args[2] if len(args) > 2 else None) is False


def test_branding_printed_in_parent_mode(tmp_path, monkeypatch):
    main_file = tmp_path / "main.py"
    main_file.write_text("")
    monkeypatch.setattr("sys.argv", [str(main_file)])

    with patch("nexelpy.mediator.mainAppBuilder.print_branding") as mock_branding:
        with patch("nexelpy.mediator.mainAppBuilder.Reloader") as mock_reloader_cls:
            mock_reloader_cls.is_child.return_value = False
            with patch.object(MainAppBuilder, "_signal_ready"):
                MainAppBuilder(file=str(main_file))
                mock_branding.assert_called_once()


def test_before_hook_route_conflict_stops_project(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["/tmp/main.py"])

    class _ConflictBuilder:
        def __init__(self, file):
            self.file = file

        def inspect(self):
            return {
                "route_modules": ["shared"],
                "middleware_modules": [],
                "run_modules": ["shared"],
                "before_modules": ["shared"],
                "after_modules": [],
            }

        def register(self, inspected=None):
            raise AssertionError("register must not run after a hook conflict")

    with patch("nexelpy.mediator.mainAppBuilder.RegistrationBuilder", _ConflictBuilder):
        with patch("nexelpy.mediator.mainAppBuilder.Reloader") as mock_reloader_cls:
            mock_reloader_cls.is_child.return_value = True
            with patch.object(MainAppBuilder, "_signal_ready"):
                with pytest.raises(SystemExit) as excinfo:
                    MainAppBuilder(file=str(tmp_path / "main.py"))
    assert excinfo.value.code == 1
