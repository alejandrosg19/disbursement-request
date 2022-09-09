from app.core.common.infraestructure.queryset import ProductsQuerySet


class ProductHandler:
    @staticmethod
    def get_product_transitions(uuid_product: str) -> object:

        filters = {
            'uuid': str(uuid_product),
        }

        product = ProductsQuerySet.find(filters)

        # TODO optimize
        result = {}
        for transition in product.transitions:
            value = product.transitions[transition]
            actions = []
            for key in value:
                for action in value[key]:
                    actions.append(action)
                result[transition] = actions

        return result
