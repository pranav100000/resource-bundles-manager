import asyncio
from typing import Annotated

import typer
from humanize import naturalsize
from rich.console import Console
from rich.table import Table

from resource_bundles.cli.client import BundleClient
from resource_bundles.cli.config import get_server_url
from resource_bundles.shared.exceptions import ClientError

console = Console()


def list_bundles(
    server: Annotated[
        str | None,
        typer.Option(
            "--server",
            "-s",
            help="Server URL",
            envvar="BUNDLE_SERVER_URL",
        ),
    ] = None,
) -> None:
    try:
        asyncio.run(_list_async(server))
    except ClientError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled[/yellow]")
        raise typer.Exit(130) from None


async def _list_async(server: str | None) -> None:
    server_url = server or get_server_url()

    async with BundleClient(server_url) as client:
        result = await client.list_bundles()

    if not result.bundles:
        console.print("[dim]No bundles found[/dim]")
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("Bundle ID", style="cyan")
    table.add_column("Files", justify="right")
    table.add_column("Size", justify="right")
    table.add_column("Created", style="dim")

    for bundle in result.bundles:
        created_str = bundle.created_at.strftime("%Y-%m-%d %H:%M")
        table.add_row(
            bundle.id,
            str(bundle.file_count),
            naturalsize(bundle.total_size),
            created_str,
        )

    console.print(table)
    console.print(f"\nTotal: {len(result.bundles)} bundle(s)")
