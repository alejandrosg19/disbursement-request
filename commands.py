import typer
from app.core.common.services import ProductsApi

app = typer.Typer()


@app.command()
def migrate_products(name: str):
    ProductsApi.set_all_products()
    typer.echo("Products migrated")


if __name__ == "__main__":
    app()
