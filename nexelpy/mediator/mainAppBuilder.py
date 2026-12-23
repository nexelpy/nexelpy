from starlette.applications import Starlette
from .reDirect import redirect_exception_handler, RedirectException
from .mainAppHelper.static_verifier import StaticProductionVerifier
from .mainAppHelper.quickEvent_debug_route import quickEventDebugRoute
import os
import sys
import inspect
from pathlib import Path
from .registerations.run_decorator import RunRegistry
from .registerations.registry import RouteRegistry
from .registerations.regestrationBuilder import RegistrationBuilder
from .websocket.connections import WebSocketConnections
from ..criptyle.nexcript.runtime_info import RuntimeInfo
from .reloader import Reloader
from .mainAppHelper import (
    print_branding,
    register_root_list,
    add_manual_route,
    setup_middlewares,
    setup_statics,
    run_app,
    resolve_secret_key,
    HookRunner,
    HookConflictError,
    SiteMap,
    collect_sitemap_entries,
)
from rich.console import Console

console = Console()

class MainAppBuilder(Starlette):
    def __init__(
        self,
        file=__file__,
        mountStatics=True,
        secretKey=None,
        ignore_watch_dirs=None,
        domain=None,
    ):
        super().__init__(exception_handlers={RedirectException: redirect_exception_handler})

        RouteRegistry().clear()

        # ---------- 1. core state ----------
        self.is_local = False
        self.session_secure = True
        self.file = file
        self.root_Path = os.path.dirname(os.path.abspath(file))
        self.AutoRegister_list: list[dict] = []
        self.Middleware_modules: list[str] = []
        self.manual_routes: list[dict] = []
        self.websocket_connections = WebSocketConnections()
        self.ignore_watch_dirs = ignore_watch_dirs or []
        self.domain = domain or ""
        self.sitemap_entries: list[dict] = []

        # ---------- 2. Detect parent vs child ----------
        try:
            is_direct_run = (
                bool(sys.argv)
                and Path(sys.argv[0]).resolve() == Path(self.file).resolve()
            )
        except (OSError, IndexError):
            is_direct_run = False
        self._is_parent = is_direct_run and not Reloader.is_child()

        # ---------- 3. Secret Key & Branding & Node ----------
        self.secretKey = resolve_secret_key(secretKey)
        has_env_key = bool(secretKey or os.getenv("NEXELPY_SECRET_KEY"))
        
        info = RuntimeInfo()
        self.has_node = info.has_node
        self.node_version_ok = info.node_version_ok
        self.node_version = info.node_version
        
        #QuickEvent
        self.quickEvent_debug_flag=False
        quickEventDebugRoute(self)

        if self._is_parent:
            print_branding(self.root_Path, self.has_node, has_secret_key=has_env_key)
        else:
            # 1. Scan + inspect once, without importing any user module.
            RunRegistry().clear()
            builder = RegistrationBuilder(self.file)
            inspected = builder.inspect()
            self.Middleware_modules = inspected["middleware_modules"]

            # 2. Run @Run("before") hooks before routes are registered.
            hooks = HookRunner(
                before_modules=inspected.get("before_modules", []),
                after_modules=inspected.get("after_modules", []),
                route_modules=inspected.get("route_modules", []),
                middleware_modules=inspected.get("middleware_modules", []),
            )
            try:
                hooks.run_before()
            except HookConflictError as error:
                console.print("\n[bold red](NexelPy Hook Error)[/bold red]")
                console.print(f"         [blue]error:[/blue] {error}")
                console.print()
                sys.exit(1)

            # 3. Import route/middleware modules → @Route registers itself.
            registered = builder.register(inspected)

            # 4. Read the routes from the registry.
            final_routes = [
                item for item in registered["routes"]
                if not item.get("manual")
            ]
            self.AutoRegister_list = final_routes

            # 5. Register routes on the Starlette app.
            register_root_list(self, final_routes)

            # 6. Execute @Run("after") hooks.
            hooks.run_after()

            # 7. Setup Middlewares.
            setup_middlewares(self)

        # ---------- 5. Production Static Files Warning & Setup ----------
        setup_statics(self, self.file, mountStatics)
        StaticProductionVerifier.verify_startup(
            mount_statics=mountStatics, 
            is_direct_run=is_direct_run, 
            is_parent=self._is_parent
        )
        self._write_sitemap()
        self._signal_ready()

    def _write_sitemap(self) -> None:
        entries = collect_sitemap_entries(self.AutoRegister_list + self.manual_routes)
        self.sitemap_entries = entries
        if entries:
            SiteMap(
                entries,
                domain=self.domain,
                output_file=Path(self.root_Path) / "sitemap.xml",
            ).write()

    def _signal_ready(self) -> None:
        path = os.getenv("NEXELPY_READY_FILE")
        if not path:
            return
        try:
            Path(path).touch()
        except Exception:
            pass

    def run(self, host="127.0.0.1", port=8000):
        self.is_local = True
        self.session_secure = False
        self.quickEvent_debug_flag=True
        run_app(self, host=host, port=port)

    def add_manual_route(self, route="", prefix="", methods=None, func=None, sitemap=False):
        return add_manual_route(
            self,
            route=route,
            prefix=prefix,
            methods=methods,
            func=func,
            sitemap=sitemap,
        )

    def route(self, route="", methods=["GET"], prefix="", sitemap=False):
        def decorator(func):
            if not inspect.iscoroutinefunction(func):
                console.print("\n[bold red](NexelPy Route Error)[/bold red]")
                console.print(f"         [blue]handler:[/blue] {func.__name__}")
                console.print(f"         [blue]error:[/blue] Handler must be async (use 'async def').")
                console.print()
                sys.exit(1)
            
            self.add_manual_route(
                route=route,
                prefix=prefix,
                methods=methods,
                func=func,
                sitemap=sitemap,
            )
            return func
        return decorator
