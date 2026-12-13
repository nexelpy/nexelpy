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
from ..criptyle.nexcript.runtime_info import RuntimeInfo
from .reloader import Reloader
from .registerations.moduleRunHasDecorator import ModuleRunHasDecorator
from .mainAppHelper import (
    print_branding,
    setup_routes,
    register_root_list,
    add_manual_route,
    setup_middlewares,
    setup_statics,
    run_app,
    resolve_secret_key
)
from rich.console import Console

console = Console()

class MainAppBuilder(Starlette):
    def __init__(self, file=__file__, mountStatics=True, secretKey=None, ignore_watch_dirs=None):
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
        self.ignore_watch_dirs = ignore_watch_dirs or []

        # ---------- 2. Detect parent vs child ----------
        is_direct_run = sys.argv[0].endswith(".py")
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
        from ..view.restApi import RestApi
        async def quickEventDebugRoute(log_level="debug"):
            x= RestApi(self.file)
            return x.RESPONSE_json(dev_mode=self.quickEvent_debug_flag,log_level=log_level,qe_debug=self.quickEvent_debug_flag)
        self.add_manual_route(prefix="/nexelpy",route="/quickevent/debug-mode",methods=["GET"],func=quickEventDebugRoute)

        if self._is_parent:
            print_branding(self.root_Path, self.has_node, has_secret_key=has_env_key)
        else:
            # 1. Scan Routes 
            result = setup_routes(self, self.file)
            self.Middleware_modules = result["middleware_modules"]
            run_modules = result.get("run_modules", [])

            # 2. Import modules with @Run decorator to trigger registration
            ModuleRunHasDecorator(run_modules).run()

            # 3. Execute Before hooks
            for func in RunRegistry().get_before():
                func()

            # 4.read the routes from the registry 
            final_routes = [
                item for item in RouteRegistry().get_all()
                if not item.get("manual")
            ]
            self.AutoRegister_list = final_routes

            # 5. Register routes
            register_root_list(self, final_routes)

            # 6. Execute After hooks
            for func in RunRegistry().get_after():
                func()

            # 7. Setup Middlewares
            setup_middlewares(self)

        # ---------- 5. Production Static Files Warning & Setup ----------
        setup_statics(self, self.file, mountStatics)
        StaticProductionVerifier.verify_startup(
            mount_statics=mountStatics, 
            is_direct_run=is_direct_run, 
            is_parent=self._is_parent
        )
        self._signal_ready()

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

    def add_manual_route(self, route="", prefix="", methods=None, func=None):
        return add_manual_route(self, route=route, prefix=prefix, methods=methods, func=func)

    def route(self, route="", methods=["GET"], prefix=""):
        def decorator(func):
            if not inspect.iscoroutinefunction(func):
                console.print("\n[bold red](NexelPy Route Error)[/bold red]")
                console.print(f"         [blue]handler:[/blue] {func.__name__}")
                console.print(f"         [blue]error:[/blue] Handler must be async (use 'async def').")
                console.print()
                sys.exit(1)
            
            self.add_manual_route(route=route, prefix=prefix, methods=methods, func=func)
            return func
        return decorator
