"""Shared CLI utilities."""

import functools
from typing import Callable, ParamSpec, TypeVar

import typer
from rich.console import Console

from resource_bundles.shared.exceptions import ClientError

console = Console()

P = ParamSpec("P")
T = TypeVar("T")


def handle_errors(func: Callable[P, T]) -> Callable[P, T]:
    """Decorator to handle common CLI errors consistently."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        try:
            return func(*args, **kwargs)
        except ClientError as e:
            console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled[/yellow]")
            raise typer.Exit(130) from None

    return wrapper
