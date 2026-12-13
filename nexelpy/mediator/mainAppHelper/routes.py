from typing import Any, Callable, Iterable
from ..registerations.regestrationBuilder import RegistrationBuilder
from ..registerations.url_checker import UrlChecker
from ..registerations.return_checker import handler_returns_none
from ..registerations.registry import RouteRegistry
from ..registerations.decorators import nexel_error
from ..wraper_handler import wraper_handler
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

def register_root_list(app, routes: list) -> None:
    """Register the scanned routes on the Starlette app."""
    for reg in routes:
        warn_if_handler_returns_none(reg["handler"])
        app.add_route(
            reg["path"],
            wraper_handler(reg["handler"]),
            methods=reg["methods"],
        )

def add_manual_route(
    app,
    route: str = "",
    prefix: str = "",
    methods: str | Iterable[str] | None = None,
    func: Callable[..., Any] | None = None,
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

    if methods is None:
        methods = ["GET"]
    elif isinstance(methods, str):
        methods = [methods.upper()]
    else:
        methods = [item.upper() for item in methods]

    registry = RouteRegistry()
    existing = registry.find_by_path(full_path)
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

    warn_if_handler_returns_none(func)

    route_data = {
        "path": full_path,
        "methods": methods,
        "handler": func,
        "module": func.__module__,
        "file": func.__code__.co_filename,
        "line": func.__code__.co_firstlineno,
        "route": route,
        "prefix": prefix,
        "manual": True,
    }
    app.manual_routes.append(route_data)
    registry.register(route_data)
    app.add_route(full_path, wraper_handler(func), methods=methods)

    # Move static mount to the end of the route list
    for index, r in enumerate(app.routes):
        if getattr(r, "name", None) == "static":
            app.routes.append(app.routes.pop(index))
            break

    return func
