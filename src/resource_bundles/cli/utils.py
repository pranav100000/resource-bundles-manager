"""Shared CLI utilities for reducing boilerplate across commands."""

import asyncio
from collections.abc import Awaitable, Callable
from functools import wraps
from typing import ParamSpec, TypeVar

import typer
from rich.console import Console

from resource_bundles.shared.exceptions import ClientError

# Shared console instance for all CLI commands
console = Console()

P = ParamSpec("P")
T = TypeVar("T")


def async_command(
    func: Callable[P, Awaitable[T]],
) -> Callable[P, None]:
    """Decorator that wraps an async function for use as a typer command.
    
    Handles:
    - Running the async function with asyncio.run()
    - ClientError exceptions (prints error and exits with code 1)
    - KeyboardInterrupt (prints cancelled message and exits with code 130)
    """

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> None:
        try:
            asyncio.run(func(*args, **kwargs))
        except ClientError as e:
            console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled[/yellow]")
            raise typer.Exit(130) from None

    return wrapper
