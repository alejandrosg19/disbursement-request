import typer
import subprocess
from app.core.common.services import ProductsApi

app = typer.Typer()


@app.command()
def migrate_products(name: str,):
    ProductsApi.set_all_products()
    typer.echo("Products migrated")


@app.command()
def migrate_db():
    """     command = "alembic upgrade head"
        try:
            subprocess.run(command,
                        shell=True,
                        check=True)
        except subprocess.CalledProcessError as e:
            print(f"Error: {e}")
    """
    """
    Use subprocess.run(['alembic', 'upgrade', 'head'])
    """
    pass


@app.command()
def delete_tables_db(name: str):
    """
    Use subprocess.run(['alembic', 'downgrade', 'base'])
    """
    pass


if __name__ == "__main__":
    app()
