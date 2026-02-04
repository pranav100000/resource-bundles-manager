"""Shared console and error handling utilities for CLI commands."""

import asyncio
from functools import wraps
from typing import Callable, ParamSpec, TypeVar

import typer
from rich.console import Console

from resource_bundles.shared.exceptions import ClientError

console = Console()

P = ParamSpec("P")
T = TypeVar("T")


def async_command(func: Callable[P, T]) -> Callable[P, None]:
    """Decorator that wraps an async CLI command with error handling.
    
    Handles:
    - Running the async function with asyncio.run()
    - ClientError exceptions (displays error and exits with code 1)
    - KeyboardInterrupt (displays cancelled message and exits with code 130)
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
