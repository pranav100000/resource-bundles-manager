import asyncio
from functools import wraps
from typing import Callable, Coroutine, ParamSpec, TypeVar

import typer
from rich.console import Console

from resource_bundles.shared.exceptions import ClientError

console = Console()

P = ParamSpec("P")
T = TypeVar("T")


def async_command(
    func: Callable[P, Coroutine[None, None, T]],
) -> Callable[P, T]:
    """Decorator to run async CLI commands with standard error handling."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        try:
            return asyncio.run(func(*args, **kwargs))
        except ClientError as e:
            console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled[/yellow]")
            raise typer.Exit(130) from None

    return wrapper


def print_error(message: str) -> None:
    """Print an error message in red."""
    console.print(f"[red]{message}[/red]")


def print_success(message: str) -> None:
    """Print a success message in green."""
    console.print(f"[bold green]{message}[/bold green]")


def print_warning(message: str) -> None:
    """Print a warning message in yellow."""
    console.print(f"[yellow]{message}[/yellow]")


def print_info(message: str) -> None:
    """Print an info message."""
    console.print(message)
