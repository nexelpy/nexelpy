from typing import Any, Callable, Iterable
from ..registerations.regestrationBuilder import RegistrationBuilder
from ..registerations.url_checker import UrlChecker
from ..registerations.sitemap_checker import normalize_sitemap
from ..registerations.return_checker import handler_returns_none
from ..registerations.registry import RouteRegistry
from ..registerations.decorators import nexel_error
from ..registerations.route_protocol import (
    normalize_methods,
    protocol_for_methods,
    validate_methods,
)
from ..wraper_handler import wraper_handler
from ..websocket.wraper_handler import websocket_wraper_handler
import inspect
import sys
from rich.console import Console

console = Console()


def warn_if_handler_returns_none(func) -> None:
    if not handler_returns_none(func):
        return

    console.print("\n[bold red](NexelPy Route Warning)[/bold red]")
    console.print(f"         [blue]handler:[/blue] {func.__name__}")
    console.print(f"         [blue]module:[/blue] {func.__module__}")
    console.print(f"         [blue]file:[/blue] {func.__code__.co_filename}")
    console.print(f"         [blue]line:[/blue] {func.__code__.co_firstlineno}")
    console.print(
        "         [blue]warning:[/blue] handler has a path that returns None "
        "(did you forget 'return x.Response()'?)"
    )
    console.print()

def setup_routes(app, file: str) -> dict:
    """Scan the project and return {'routes': [...], 'middleware_modules': [...]}."""
    return RegistrationBuilder(file).run()


def _add_websocket_route(app, path: str, endpoint) -> None:
    router = getattr(app, "router", None)
    if router is not None and hasattr(router, "add_websocket_route"):
        router.add_websocket_route(path, endpoint)
        return
    app.add_websocket_route(path, endpoint)


def register_root_list(app, routes: list) -> None:
    """Register the scanned routes on the Starlette app."""
    for reg in routes:
        methods = normalize_methods(reg.get("methods"))
        protocol = reg.get("protocol") or protocol_for_methods(methods)
        if protocol == "websocket":
            _add_websocket_route(
                app,
                reg["path"],
                websocket_wraper_handler(reg["handler"]),
            )
        else:
            warn_if_handler_returns_none(reg["handler"])
            app.add_route(
                reg["path"],
                wraper_handler(reg["handler"]),
                methods=methods,
            )

def add_manual_route(
    app,
    route: str = "",
    prefix: str | Iterable[str] = "",
    methods: str | Iterable[str] | None = None,
    func: Callable[..., Any] | None = None,
    sitemap: bool | dict[str, str] = False,
) -> Callable[..., Any]:
    """Add a route manually (used by `add_manual_route` and `@app.route`)."""
    if func is None or not callable(func):
        raise TypeError("func must be a callable function")

    is_valid, full_path = UrlChecker.check(route, prefix)
    

    if not is_valid:
        console.print("\n[bold red](NexelPy Route Error)[/bold red]")
        console.print(f"         [blue]handler:[/blue] {func.__name__}")
        console.print(f"         [blue]route:[/blue] {route}")
        console.print(f"         [blue]prefix:[/blue] {prefix}")
        console.print(f"         [blue]error:[/blue] {full_path}")
        console.print()
        sys.exit(1)

    ok_methods, methods_result = validate_methods(methods)
    if not ok_methods:
        console.print("\n[bold red](NexelPy Route Error)[/bold red]")
        console.print(f"         [blue]handler:[/blue] {func.__name__}")
        console.print(f"         [blue]methods:[/blue] {methods}")
        console.print(f"         [blue]error:[/blue] {methods_result}")
        console.print()
        sys.exit(1)

    methods = methods_result
    protocol = protocol_for_methods(methods)

    ok_sitemap, sitemap_value, sitemap_error = normalize_sitemap(sitemap)
    if not ok_sitemap:
        console.print("\n[bold red](NexelPy Route Error)[/bold red]")
        console.print(f"         [blue]handler:[/blue] {func.__name__}")
        console.print(f"         [blue]sitemap:[/blue] {sitemap}")
        console.print(f"         [blue]error:[/blue] {sitemap_error}")
        console.print()
        sys.exit(1)

    registry = RouteRegistry()
    existing = registry.find_by_path(full_path, protocol=protocol)
    if existing:
        nexel_error(
            "Route",
            type="DuplicateRouteError",
            path=full_path,
            new_module=func.__module__,
            new_line=func.__code__.co_firstlineno,
            old_module=existing.get("module"),
            old_line=existing.get("line"),
            message="Duplicate route detected")

    if protocol != "websocket":
        warn_if_handler_returns_none(func)

    route_data = {
        "path": full_path,
        "methods": methods,
        "protocol": protocol,
        "handler": func,
        "module": func.__module__,
        "file": func.__code__.co_filename,
        "line": func.__code__.co_firstlineno,
        "route": route,
        "prefix": UrlChecker.normalize_prefix(prefix),
        "sitemap": sitemap_value,
        "manual": True,
    }
    app.manual_routes.append(route_data)
    registry.register(route_data)
    if protocol == "websocket":
        _add_websocket_route(app, full_path, websocket_wraper_handler(func))
    else:
        app.add_route(full_path, wraper_handler(func), methods=methods)

    # Move static mount to the end of the route list
    for index, r in enumerate(app.routes):
        if getattr(r, "name", None) == "static":
            app.routes.append(app.routes.pop(index))
            break

    if sitemap_value is not False:
        refresh = getattr(app, "_write_sitemap", None)
        if callable(refresh):
            refresh()

    return func
