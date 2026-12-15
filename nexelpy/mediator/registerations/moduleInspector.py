import ast
import sys
from pathlib import Path
from rich.console import Console
from datetime import datetime

console = Console()


class ModuleInspector:
    def __init__(self, file: Path, scan_python_file: list):
        self._file = file.resolve() if file else None
        self._root = self._file.parent if self._file else None
        self._scan_python_file = scan_python_file
        self._route_modules = []
        self._middleware_modules = []
        self._run_modules = []
        self._before_modules = []
        self._after_modules = []
        
    def run(self) -> dict:
        """
        Returns:
            {
                "route_modules": [...],
                "middleware_modules": [...],
                "run_modules": [...],
                "before_modules": [...],
                "after_modules": [...],
            }
        """
        self._route_modules = []
        self._middleware_modules = []
        self._run_modules = []
        self._before_modules = []
        self._after_modules = []
        if not self._root:
            console.print("[red]Error: root project not set.[/red]")
            return {
                "route_modules": [],
                "middleware_modules": [],
                "run_modules": [],
                "before_modules": [],
                "after_modules": [],
            }

        for module_name in self._scan_python_file:
            file_path = self._root / (module_name.replace('.', '/') + '.py')

            if not file_path.exists():
                file_path = self._root / module_name.replace('.', '/') / '__init__.py'

            if not file_path.exists():
                continue

            try:
                source = file_path.read_text(encoding='utf-8')
                tree = ast.parse(source, filename=str(file_path))
            except SyntaxError as e:
                console.print(
                    f"\n[yellow]{datetime.now().strftime('%H:%M:%S')}[/yellow] "
                    f"[bold red](nexelpy Inspector Error):[/bold red]"
                )
                console.print(f"         [blue]module:[/blue] {module_name}")
                console.print(f"         [blue]file:[/blue] {file_path}")
                console.print(f"         [blue]type:[/blue] {e.msg}")
                console.print(f"         [blue]line:[/blue] {e.lineno}")
                if e.text:
                    console.print(f"         [blue]code:[/blue] {e.text.strip()}")
                console.print()
                sys.exit(1)

            found_route = False
            found_middleware = False
            found_run = False
            found_before = False
            found_after = False

            for node in ast.walk(tree):
                if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue

                for dec in node.decorator_list:
                    decorator_name = self._extract_decorator_name(dec)
                    if decorator_name == 'Route':
                        if not found_route:
                            self._route_modules.append(module_name)
                            found_route = True
                    elif decorator_name == 'Middleware':
                        if not found_middleware:
                            self._middleware_modules.append(module_name)
                            found_middleware = True
                    elif decorator_name == 'Run':
                        when = self._run_when(dec)
                        if when == 'after':
                            if not found_after:
                                self._after_modules.append(module_name)
                                found_after = True
                        else:
                            if not found_before:
                                self._before_modules.append(module_name)
                                found_before = True
                        if not found_run:
                            self._run_modules.append(module_name)
                            found_run = True

                if (
                    found_route
                    and found_middleware
                    and found_run
                    and found_before
                    and found_after
                ):
                    break

        return {
            "route_modules": self._route_modules,
            "middleware_modules": self._middleware_modules,
            "run_modules": self._run_modules,
            "before_modules": self._before_modules,
            "after_modules": self._after_modules,
        }

    @staticmethod
    def _run_when(dec) -> str:
        """Return 'before' or 'after' for a ``@Run(...)`` decorator.

        Non-literal arguments default to 'before' (the safe default).
        """
        if isinstance(dec, ast.Call) and dec.args:
            arg = dec.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                return arg.value
        return "before"

    @staticmethod
    def _extract_decorator_name(dec) -> str:
        if isinstance(dec, ast.Name):
            return dec.id
        if isinstance(dec, ast.Attribute):
            return dec.attr
        if isinstance(dec, ast.Call):
            if isinstance(dec.func, ast.Name):
                return dec.func.id
            if isinstance(dec.func, ast.Attribute):
                return dec.func.attr
        return ''
