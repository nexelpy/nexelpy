import pytest
from unittest.mock import MagicMock, patch
from nexelpy.mediator.mainAppHelper.routes import (
    setup_routes,
    register_root_list,
    add_manual_route,
)
from nexelpy.mediator.registerations.decorators import Route
from nexelpy.mediator.registerations.registry import RouteRegistry


@pytest.fixture(autouse=True)
def clear_registry():
    RouteRegistry().clear()
    yield
    RouteRegistry().clear()


def test_setup_routes_calls_registration_builder(tmp_path):
    main = tmp_path / "main.py"
    main.touch()
    fake_result = {
        "routes": [{"path": "/a", "handler": lambda: None, "methods": ["GET"]}],
        "middleware_modules": [],
    }

    with patch(
        "nexelpy.mediator.mainAppHelper.routes.RegistrationBuilder"
    ) as mock_builder:
        mock_instance = MagicMock()
        mock_instance.run.return_value = fake_result
        mock_builder.return_value = mock_instance

        result = setup_routes(app=None, file=str(main))
        mock_builder.assert_called_once_with(str(main))
        assert result == fake_result


def test_register_root_list_adds_wrapped_routes():
    async def handler():
        return "x"

    app = MagicMock()
    routes = [
        {"path": "/a", "handler": handler, "methods": ["GET"]},
        {"path": "/b", "handler": handler, "methods": ["POST"]},
    ]

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        register_root_list(app, routes)
        assert app.add_route.call_count == 2
        assert mock_wrap.call_count == 2


def _make_app():
    app = MagicMock()
    app.routes = []
    app.manual_routes = []
    return app


def test_add_manual_route_with_defaults():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        result = add_manual_route(app, route="/x", func=handler)
        assert result is handler
        assert app.manual_routes[-1]["path"] == "/x"
        assert app.manual_routes[-1]["methods"] == ["GET"]


def test_add_manual_route_with_methods_string():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/x", methods="post", func=handler)
        assert app.manual_routes[-1]["methods"] == ["POST"]


def test_add_manual_route_with_methods_iterable():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/x", methods=["get", "post"], func=handler)
        assert app.manual_routes[-1]["methods"] == ["GET", "POST"]


def test_add_manual_route_func_not_callable_raises():
    app = _make_app()
    with pytest.raises(TypeError, match="func must be a callable"):
        add_manual_route(app, route="/x", func=None)


def test_add_manual_route_invalid_path_raises(capsys):
    app = _make_app()

    async def handler():
        return "x"

    with pytest.raises(SystemExit) as exc_info:
        add_manual_route(app, route="bad-path", func=handler)
    
    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "route must start with '/'" in captured.out


def test_add_manual_route_with_prefix():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/u", prefix="/api", func=handler)
        assert app.manual_routes[-1]["path"] == "/api/u"
        assert app.manual_routes[-1]["prefix"] == "/api"


def test_add_manual_route_with_list_prefix():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/index", prefix=["/docs", "/fa"], func=handler)
        assert app.manual_routes[-1]["path"] == "/docs/fa/index"
        assert app.manual_routes[-1]["prefix"] == "/docs/fa"


def test_add_manual_route_with_sitemap():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(
            app,
            route="/about",
            func=handler,
            sitemap={"lastmod": "2026-12-17"},
        )
        assert app.manual_routes[-1]["sitemap"] == {"lastmod": "2026-12-17"}


def test_add_manual_route_moves_static_to_end():
    from starlette.routing import Mount

    async def handler():
        return "x"

    app = _make_app()
    static_mount = Mount("/", app=MagicMock(), name="static")
    app.routes = [static_mount]

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        app.add_route.side_effect = lambda path, fn, methods: app.routes.append(
            Mount(path, app=fn, name="manual")
        )
        add_manual_route(app, route="/x", func=handler)
        assert app.routes[-1] is static_mount


def test_add_manual_route_records_metadata():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/meta", func=handler)
        data = app.manual_routes[-1]
        assert data["handler"] is handler
        assert data["route"] == "/meta"
        assert data["module"] == handler.__module__
        assert "line" in data
        assert "file" in data
        assert data["manual"] is True


def test_add_manual_route_registers_in_registry():
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/registered", func=handler)

    registered = RouteRegistry().find_by_path("/registered")
    assert registered is not None
    assert registered["handler"] is handler
    assert registered["manual"] is True


def test_add_manual_route_duplicate_manual_raises(capsys):
    app = _make_app()

    async def handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/dup", func=handler)

        with pytest.raises(SystemExit) as exc_info:
            add_manual_route(app, route="/dup", func=handler)

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Duplicate route detected" in captured.out
    assert "/dup" in captured.out


def test_add_manual_route_duplicate_auto_raises(capsys):
    app = _make_app()

    @Route("/auto-dup")
    async def auto_handler():
        return "x"

    async def manual_handler():
        return "x"

    with pytest.raises(SystemExit) as exc_info:
        add_manual_route(app, route="/auto-dup", func=manual_handler)

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Duplicate route detected" in captured.out
    assert "/auto-dup" in captured.out


def test_route_decorator_duplicate_manual_raises(capsys):
    app = _make_app()

    async def manual_handler():
        return "x"

    with patch("nexelpy.mediator.mainAppHelper.routes.wraper_handler") as mock_wrap:
        mock_wrap.return_value = "wrapped"
        add_manual_route(app, route="/manual-dup", func=manual_handler)

        with pytest.raises(SystemExit) as exc_info:
            @Route("/manual-dup")
            async def auto_handler():
                return "x"

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Duplicate route detected" in captured.out
    assert "/manual-dup" in captured.out



def test_registration_builder_get_routes_and_find(tmp_path):
    from nexelpy.mediator.registerations.regestrationBuilder import RegistrationBuilder

    main = tmp_path / "main.py"
    main.touch()

    with patch("nexelpy.mediator.registerations.regestrationBuilder.ModuleScanner") as mock_scanner, \
         patch("nexelpy.mediator.registerations.regestrationBuilder.ModuleInspector") as mock_inspector, \
         patch("nexelpy.mediator.registerations.regestrationBuilder.ModuleRunHasDecorator"):
        mock_scanner.return_value.run.return_value = ["a"]
        mock_inspector.return_value.run.return_value = {
            "route_modules": [],
            "middleware_modules": [],
             "run_modules": []
        }

        builder = RegistrationBuilder(str(main))
        builder.run()

        assert builder.get_routes() == []

        # find for non-existent path
        assert builder.get_route_by_path("/nope") is None
