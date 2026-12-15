from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Token:
    kind: str
    text: str
    start: int
    end: int
    start_row: int = 0
    start_col: int = 0
    end_row: int = 0
    end_col: int = 0
