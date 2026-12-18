from __future__ import annotations
import sys
import inspect
from datetime import datetime
from typing import Callable, Iterable, Any
from rich.console import Console
from .registry import RouteRegistry
from .url_checker import UrlChecker
from .sitemap_checker import normalize_sitemap
from .route_protocol import protocol_for_methods, validate_methods

console = Console()
registry = RouteRegistry()


def nexel_error(source: str, **info: Any) -> None:
    now = datetime.now()
    console.print(
        f"\n[yellow]{now.strftime('%H:%M:%S')}[/yellow] "
        f"[bold red](nexelpy {source})[/bold red]"
    )
    for key, value in info.items():
        console.print(f"         [blue]{key}:[/blue] {value}")
    console.print()
    sys.exit(1)


def Route(
    route: str = "/",
    methods: Iterable[str] | None = ["GET"],
    prefix: str | Iterable[str] | None = "",
    sitemap: bool | dict[str, str] = False,
):
    
    def decorator(func: Callable) -> Callable:
        module = func.__module__

        try:
            line = inspect.getsourcelines(func)[1]
        except Exception:
            line = None

        # --------------------------------------------------
        # --------------------------------------------------
        if not inspect.iscoroutinefunction(func):
            nexel_error(
                "Route",
                type="SyncFunctionError",
                module=module,
                line=line,
                handler=func.__name__,
                message="Handler must be async (use async def)")
        # --------------------------------------------------
        # --------------------------------------------------
        ok, result = UrlChecker.check(route, prefix)

        if not ok:
            nexel_error(
                "Route",
                type="InvalidRouteError",
                module=module,
                line=line,
                route=route,
                prefix=prefix,
                handler=func.__name__,
                message=result)

        full_path = result

        # --------------------------------------------------
        # --------------------------------------------------
        ok_methods, methods_result = validate_methods(methods)
        if not ok_methods:
            nexel_error(
                "Route",
                type="InvalidMethodsError",
                module=module,
                line=line,
                handler=func.__name__,
                methods=methods,
                message=methods_result)

        normalized_methods = methods_result
        protocol = protocol_for_methods(normalized_methods)

        ok_sitemap, sitemap_value, sitemap_error = normalize_sitemap(sitemap)
        if not ok_sitemap:
            nexel_error(
                "Route",
                type="InvalidSitemapError",
                module=module,
                line=line,
                handler=func.__name__,
                sitemap=sitemap,
                message=sitemap_error)

        existing = registry.find_by_path(full_path, protocol=protocol)
        if existing:
            nexel_error(
                "Route",
                type="DuplicateRouteError",
                path=full_path,
                new_module=module,
                new_line=line,
                old_module=existing.get("module"),
                old_line=existing.get("line"),
                message="Duplicate route detected")

        # --------------------------------------------------
        # --------------------------------------------------
        registry.register({
            "path": full_path,
            "methods": normalized_methods,
            "protocol": protocol,
            "handler": func,
            "module": module,
            "line": line,
            "route": route or "",
            "prefix": UrlChecker.normalize_prefix(prefix),
            "sitemap": sitemap_value,
            "manual": False,})
        return func

    return decorator
