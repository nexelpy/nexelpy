"""Run the built-in ``@Run`` hooks in the right order.

The inspector returns the modules that declare ``@Run("before")`` and
``@Run("after")`` hooks. :class:`HookRunner` imports those modules (which
registers the hooks in :class:`RunRegistry`) and then executes them.
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Iterable, Optional

from ..registerations.moduleRunHasDecorator import ModuleRunHasDecorator
from ..registerations.run_decorator import RunRegistry


class HookConflictError(Exception):
    """Raised when a module mixes ``@Run("before")`` with ``@Route``.

    Importing such a module to run its before-hook would also register its
    route, breaking the guarantee that before-hooks run before routes are
    registered. ``@Run("after")`` is allowed because the module is imported
    during the registration phase anyway (the import is cached), so the route
    registers exactly once and the hook still runs afterwards.
    """


def _call_hook(func) -> None:
    """Call a hook, awaiting it when it is an ``async def``."""
    if inspect.iscoroutinefunction(func):
        asyncio.run(func())
        return
    func()


class HookRunner:
    """Import and execute ``before`` / ``after`` hook modules."""

    def __init__(
        self,
        before_modules: Optional[Iterable[str]] = None,
        after_modules: Optional[Iterable[str]] = None,
        route_modules: Optional[Iterable[str]] = None,
        middleware_modules: Optional[Iterable[str]] = None,
    ) -> None:
        self.before_modules = list(before_modules or [])
        self.after_modules = list(after_modules or [])
        self.route_modules = list(route_modules or [])
        self.middleware_modules = list(middleware_modules or [])

    def _validate(self) -> None:
        """Reject only the combinations that actually break the run order.

        ``before`` + ``route`` is the one unsafe pair: importing the module to
        run its before-hook also registers its route, so the route would be
        registered before the before-hooks run.

        The other combinations are safe and therefore allowed:

        * ``before`` + ``after`` in one module: the module is imported in the
          before phase, both hooks register, and the after hook still runs in
          the after phase.
        * ``after`` + ``route`` in one module: the module is imported during
          registration, its route registers exactly once, and the after hook
          runs afterwards.
        * ``middleware`` mixed with any of ``before`` / ``after`` / ``route``:
          middleware registers itself when the module is first imported, and
          ``setup_middlewares`` only reads the registry after all imports. The
          import cache guarantees a single registration, so no ordering or
          double-registration problem exists.
        """
        before = set(self.before_modules)
        routes = set(self.route_modules)

        before_route = sorted(before & routes)
        if before_route:
            joined = ", ".join(before_route)
            raise HookConflictError(
                "a module cannot declare both @Run(\"before\") and @Route: "
                f"{joined}. Move the before-hook to its own module, or use "
                "@Run(\"after\") if the hook must live next to the route."
            )

    @staticmethod
    def _import(modules: Iterable[str]) -> None:
        modules = list(modules)
        if modules:
            ModuleRunHasDecorator(modules).run()

    def run_before(self) -> None:
        """Import before-hook modules, then run every registered before hook."""
        self._validate()
        self._import(self.before_modules)
        for func in RunRegistry().get_before():
            _call_hook(func)

    def run_after(self) -> None:
        """Import after-hook modules, then run every registered after hook."""
        self._import(self.after_modules)
        for func in RunRegistry().get_after():
            _call_hook(func)
