import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer
from humanize import naturalsize
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
)

from resource_bundles.cli.client import BundleClient
from resource_bundles.cli.config import get_server_url
from resource_bundles.cli.file_collector import CollectedFile, FileCollector
from resource_bundles.shared.exceptions import ClientError
from resource_bundles.shared.models import CreateBundleRequest, CreateBundleResponse

console = Console()


@dataclass
class UploadPlan:
    to_upload: list[tuple[str, Path]]
    skip_count: int
    skip_size: int
    upload_size: int


def create(
    paths: Annotated[
        list[Path],
        typer.Argument(
            help="Files or directories to include in the bundle",
            exists=True,
        ),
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
        asyncio.run(_create_async(paths, server))
    except ClientError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled[/yellow]")
        raise typer.Exit(130) from None


def _collect_files(paths: list[Path]) -> list[CollectedFile]:
    with console.status("[bold blue]Collecting files..."):
        collector = FileCollector()
        collected = collector.collect(paths)

    if not collected:
        console.print("[yellow]No files found to bundle[/yellow]")
        raise typer.Exit(0)

    total_size = sum(f.size for f in collected)
    console.print(f"Found {len(collected)} files ({naturalsize(total_size)} total)")
    return collected


async def _plan_uploads(
    client: BundleClient, collected: list[CollectedFile]
) -> UploadPlan:
    with console.status("[bold blue]Checking for existing files..."):
        hashes = [f.hash for f in collected]
        check_result = await client.check_blobs(hashes)

    missing_set = set(check_result.missing)
    to_upload = [(f.hash, f.absolute_path) for f in collected if f.hash in missing_set]

    skip_count = len(collected) - len(to_upload)
    skip_size = sum(f.size for f in collected if f.hash not in missing_set)
    upload_size = sum(f.size for f in collected if f.hash in missing_set)

    return UploadPlan(
        to_upload=to_upload,
        skip_count=skip_count,
        skip_size=skip_size,
        upload_size=upload_size,
    )


async def _upload_files(client: BundleClient, plan: UploadPlan) -> None:
    if plan.skip_count > 0:
        console.print(
            f"Skipping {plan.skip_count} files already uploaded "
            f"({naturalsize(plan.skip_size)})"
        )

    if not plan.to_upload:
        return

    console.print(
        f"Uploading {len(plan.to_upload)} new files "
        f"({naturalsize(plan.upload_size)})..."
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("Uploading", total=len(plan.to_upload))

        def on_progress(_hash: str, _path: Path) -> None:
            progress.advance(task)

        await client.upload_blobs_parallel(
            plan.to_upload,
            max_concurrent=5,
            progress_callback=on_progress,
        )


def _print_success(result: CreateBundleResponse) -> None:
    console.print()
    console.print("[bold green]Bundle created successfully![/bold green]")
    console.print(f"  Bundle ID: {result.id}")
    console.print(f"  Files: {result.file_count}")
    console.print(f"  Total size: {naturalsize(result.total_size)}")


async def _create_async(paths: list[Path], server: str | None) -> None:
    server_url = server or get_server_url()
    collector = FileCollector()

    collected = _collect_files(paths)

    async with BundleClient(server_url) as client:
        plan = await _plan_uploads(client, collected)
        await _upload_files(client, plan)

        with console.status("[bold blue]Creating bundle..."):
            file_entries = collector.to_file_entries(collected)
            request = CreateBundleRequest(files=file_entries)
            result = await client.create_bundle(request)

    _print_success(result)
