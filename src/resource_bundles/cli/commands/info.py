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


def info(
    bundle_id: Annotated[
        str,
        typer.Argument(help="Bundle ID to show info for"),
    ],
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
        asyncio.run(_info_async(bundle_id, server))
    except ClientError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled[/yellow]")
        raise typer.Exit(130) from None


async def _info_async(bundle_id: str, server: str | None) -> None:
    server_url = server or get_server_url()

    async with BundleClient(server_url) as client:
        bundle = await client.get_bundle(bundle_id)

    console.print(f"[bold]Bundle:[/bold] {bundle.id}")
    console.print(
        f"[bold]Created:[/bold] {bundle.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    )
    console.print(f"[bold]Files:[/bold] {bundle.file_count}")
    console.print(f"[bold]Total size:[/bold] {naturalsize(bundle.total_size)}")
    console.print()

    console.print("[bold]Files:[/bold]")
    table = Table(show_header=True, header_style="bold", show_lines=False)
    table.add_column("Path", style="cyan")
    table.add_column("Size", justify="right")
    table.add_column("Hash", style="dim")

    for file in bundle.files:
        hash_display = file.hash[:16] + "..."
        table.add_row(
            file.path,
            naturalsize(file.size),
            hash_display,
        )

    console.print(table)
