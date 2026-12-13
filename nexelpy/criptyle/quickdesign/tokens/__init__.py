"""Compile-time token resolution: ``@variables`` and ``@@macros``."""

from .macros import MacroTable
from .variables import VariableTable

__all__ = ["VariableTable", "MacroTable"]
