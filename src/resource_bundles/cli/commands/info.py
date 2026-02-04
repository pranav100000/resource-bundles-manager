from typing import Annotated

import typer
from humanize import naturalsize
from rich.table import Table

from resource_bundles.cli.client import BundleClient
from resource_bundles.cli.commands.base import async_command, console, print_info
from resource_bundles.cli.config import get_server_url


@async_command
async def info(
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
    server_url = server or get_server_url()

    async with BundleClient(server_url) as client:
        bundle = await client.get_bundle(bundle_id)

    print_info(f"[bold]Bundle:[/bold] {bundle.id}")
    print_info(
        f"[bold]Created:[/bold] {bundle.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    )
    print_info(f"[bold]Files:[/bold] {bundle.file_count}")
    print_info(f"[bold]Total size:[/bold] {naturalsize(bundle.total_size)}")
    print_info("")

    print_info("[bold]Files:[/bold]")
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
