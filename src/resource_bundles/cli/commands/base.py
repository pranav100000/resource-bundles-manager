"""Base utilities for CLI commands."""

import asyncio
from collections.abc import Awaitable, Callable
from functools import wraps
from typing import ParamSpec, TypeVar

import typer
from rich.console import Console

from resource_bundles.shared.exceptions import ClientError

# Shared console instance for all commands
console = Console()

P = ParamSpec("P")
T = TypeVar("T")


def async_command(
    func: Callable[P, Awaitable[T]],
) -> Callable[P, T | None]:
    """
    Decorator to convert an async function into a sync CLI command.

    Handles:
    - Running the async function with asyncio.run()
    - Catching ClientError and displaying user-friendly error messages
    - Catching KeyboardInterrupt for graceful cancellation
    """

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T | None:
        try:
            return asyncio.run(func(*args, **kwargs))
        except ClientError as e:
            console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled[/yellow]")
            raise typer.Exit(130) from None

    return wrapper
