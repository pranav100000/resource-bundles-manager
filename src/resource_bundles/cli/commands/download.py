import asyncio
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    TextColumn,
    TransferSpeedColumn,
)

from resource_bundles.cli.client import BundleClient
from resource_bundles.cli.config import get_server_url
from resource_bundles.shared.exceptions import ClientError

console = Console()


def download(
    bundle_id: Annotated[
        str,
        typer.Argument(help="Bundle ID to download"),
    ],
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Output directory",
        ),
    ] = Path("."),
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
        asyncio.run(_download_async(bundle_id, output, server))
    except ClientError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled[/yellow]")
        raise typer.Exit(130) from None


async def _download_async(bundle_id: str, output: Path, server: str | None) -> None:
    server_url = server or get_server_url()

    output.mkdir(parents=True, exist_ok=True)

    console.print(f"Downloading bundle {bundle_id}...")

    async with BundleClient(server_url) as client:
        bundle = await client.get_bundle(bundle_id)
        total_size = bundle.total_size

        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Downloading", total=total_size)

            def on_progress(bytes_downloaded: int) -> None:
                progress.advance(task, bytes_downloaded)

            file_path = await client.download_bundle(
                bundle_id,
                output,
                progress_callback=on_progress,
            )

    console.print()
    console.print(f"[bold green]Downloaded to: {file_path}[/bold green]")
    console.print(f"  Extract with: tar -xzf {file_path.name}")
