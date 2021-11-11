from app.core.common.services import ProductsApi


class CommandsHandler:
    @staticmethod
    def migrate_products() -> str:
        ProductsApi.set_all_products()
        return "Products migrated"
