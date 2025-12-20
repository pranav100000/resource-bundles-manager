import typer

from resource_bundles.cli.commands.create import create
from resource_bundles.cli.commands.download import download
from resource_bundles.cli.commands.info import info
from resource_bundles.cli.commands.list import list_bundles

app = typer.Typer(
    name="bundle",
    help="Resource bundle manager with content-addressable storage.",
    no_args_is_help=True,
)

app.command(name="create")(create)
app.command(name="list")(list_bundles)
app.command(name="download")(download)
app.command(name="info")(info)


if __name__ == "__main__":
    app()
