import typer
import subprocess
from app.core.common.services import ProductsApi

app = typer.Typer()


@app.command()
def migrate_products(name: str,):
    ProductsApi.set_all_products()
    typer.echo("Products migrated")


@app.command()
def migrate_db(name: str):
    subprocess.run(['alembic', 'upgrade', 'head'], shell=False)


@app.command()
def delete_tables_db(name: str):
    subprocess.run(['alembic', 'downgrade', 'base'], shell=False)


if __name__ == "__main__":
    app()
