from app.core.common.services import ProductsApi
from app.core.common.exceptions import (
    NotDataProducts
)
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet
)


class ProductProcess:

    @staticmethod
    def find_or_get_from_api(query: dict) -> object:
        """[summary]
​
        Args:
            query (dict): {
                "uuid": "51a21f3e-d2ec-1a74-b459-24d71868d1710"
            }
​
        Returns:
            object: [description]
        """
        product = ProductsQuerySet.find(query)
        key = list(query.keys())[0]

        if not product:
            product = ProductProcess.get_and_save_from_api(query[key])
        return product

    @staticmethod
    def get_and_save_from_api(uuid: str) -> object:
        """[summary]
​
        Args:
            uuid (str): [description]
​
        Raises:
            NotDataProducts: [description]
​
        Returns:
            object: [description]
        """
        info_products = ProductsApi._get_data()
        data = info_products.get("data", None)

        if not data:
            raise NotDataProducts

        try:
            pre_save_product = next(
                item for item in data if item["uuid"] == uuid)
        except Exception:
            raise NotDataProducts

        query = {
            "uuid": pre_save_product["uuid"]
        }

        product = ProductsQuerySet.find(query)

        if not product:
            product = ProductsQuerySet.save_record(pre_save_product)

        return product
