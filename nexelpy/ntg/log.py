"""Rich-styled logging for the NTG build step.

Keeps NTG output consistent with the rest of NexelPy's ``[NexelPy ...]``
log lines. Build errors are reported in the shared error-logger style but
never raise or stop the application.
"""

from __future__ import annotations

from datetime import datetime

from rich.console import Console

_out = Console()
_err = Console(stderr=True)


def log_summary(total: int, built: int, unchanged: int, errors: int) -> None:
    _out.print(
        f"[bold][NexelPy NTG][/bold] [blue]files with ntg:[/blue] {total} "
        f"[green](built {built}, unchanged {unchanged}, errors {errors})[/green]"
    )


def log_error(path, error) -> None:
    now = datetime.now().strftime("%H:%M:%S")
    line = getattr(error, "line", None)
    column = getattr(error, "column", None)
    message = getattr(error, "message", str(error))
    _err.print(
        f"\n[yellow]{now}[/yellow] "
        f"[bold red](nexelpy NTG Error)[/bold red]"
    )
    _err.print(f"         [blue]file:[/blue] {path}")
    if line is not None:
        location = f"{line}"
        if column is not None:
            location += f" [blue]column:[/blue] {column}"
        _err.print(f"         [blue]linenumber:[/blue] {location}")
    _err.print(f"         [blue]type:[/blue] {type(error).__name__}")
    _err.print(f"         [blue]message:[/blue] {message}")
    _err.print()
