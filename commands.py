import typer
import subprocess
from app.core.common.services import ProductsApi

app = typer.Typer()


@app.command()
def migrate_products(name: str):
    ProductsApi.set_all_products()
    typer.echo("Products migrated")


@app.command()
def migrate_db(name: str):
    subprocess.run(['alembic', 'upgrade', 'head'])


if __name__ == "__main__":
    app()
