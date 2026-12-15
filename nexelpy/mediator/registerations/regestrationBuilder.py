from pathlib import Path
from typing import List, Dict, Optional
from rich.console import Console
from .moduleScanner import ModuleScanner
from .moduleInspector import ModuleInspector
from .moduleRunHasDecorator import ModuleRunHasDecorator
from .registry import RouteRegistry

console = Console()


class RegistrationBuilder:

    def __init__(self, file: Path | str):
        self._file = Path(file).resolve()
        self._root = self._file.parent
        self._registry = RouteRegistry()
        self._scanned_modules: List[str] = []
        self._route_modules: List[str] = []
        self._middleware_modules: List[str] = []
        self._run_modules: List[str] = []
        self._before_modules: List[str] = []
        self._after_modules: List[str] = []
        self._registered_routes: List[Dict] = []

    def inspect(self) -> Dict:
        """Scan and inspect the project without importing any user module.

        Returns the module lists discovered by :class:`ModuleInspector`,
        including the ``before_modules`` / ``after_modules`` hook lists.
        """
        console.print("=" * 80)
        scanner = ModuleScanner(self._file)
        self._scanned_modules = scanner.run()
        console.print(
            f"[bold][NexelPy Scanner][/bold] [blue]Scanned modules : [/blue]"
            f"{len(self._scanned_modules)}"
        )

        inspector = ModuleInspector(self._file, self._scanned_modules)
        inspected = inspector.run()
        self._route_modules = inspected["route_modules"]
        self._middleware_modules = inspected["middleware_modules"]
        self._run_modules = inspected["run_modules"]
        self._before_modules = inspected.get("before_modules", [])
        self._after_modules = inspected.get("after_modules", [])

        console.print(
            f"[bold][NexelPy Inspector][/bold] [blue]modules with Route :[/blue] "
            f"{len(self._route_modules)}"
        )
        console.print(
            f"[bold][NexelPy Inspector][/bold] [blue]modules with Middleware :[/blue] "
            f"{len(self._middleware_modules)}"
        )

        console.print(
            f"[bold][NexelPy Inspector][/bold] [blue]modules with Run :[/blue] "
            f"{len(self._run_modules)}"
        )

        return {
            "route_modules": self._route_modules,
            "middleware_modules": self._middleware_modules,
            "run_modules": self._run_modules,
            "before_modules": self._before_modules,
            "after_modules": self._after_modules,
        }

    def register(self, inspected: Optional[Dict] = None) -> Dict:
        """Import middleware/route modules so decorators register themselves.

        Returns the registered routes together with the module lists.
        """
        if inspected is not None:
            self._route_modules = inspected.get(
                "route_modules", self._route_modules
            )
            self._middleware_modules = inspected.get(
                "middleware_modules", self._middleware_modules
            )
            self._run_modules = inspected.get("run_modules", self._run_modules)
            self._before_modules = inspected.get(
                "before_modules", self._before_modules
            )
            self._after_modules = inspected.get(
                "after_modules", self._after_modules
            )

        if self._middleware_modules:
            runner_middleware = ModuleRunHasDecorator(self._middleware_modules)
            runner_middleware.run()

        if self._route_modules:
            runner_route = ModuleRunHasDecorator(self._route_modules)
            runner_route.run()

        self._registered_routes = self._registry.get_all()

        return {
            "routes": self._registered_routes,
            "middleware_modules": self._middleware_modules,
            "run_modules": self._run_modules,
            "before_modules": self._before_modules,
            "after_modules": self._after_modules,
        }

    def run(self) -> Dict:
        """Inspect then register in one call (legacy convenience)."""
        inspected = self.inspect()
        return self.register(inspected)

    def get_routes(self) -> List[Dict]:
        return self._registered_routes

    def get_route_by_path(self, path: str) -> Optional[Dict]:
        for item in self._registered_routes:
            if item.get("path") == path:
                return item
        return None
