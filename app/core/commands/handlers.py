from app.core.common.services import ProductsApi
from app.core.common.infraestructure.credit_process import CreditProccess
from app.core.common.infraestructure.queryset import CreditRequestQuerySet

class CommandsHandler:
    @staticmethod
    def migrate_products() -> str:
        ProductsApi.set_all_products()
        return "Products migrated"
    
    @staticmethod
    def migrate_credit_request(code: str) -> str:
        if not code:
            raise RuntimeError("it is necessary to send a credit request")

        CreditRequestQuerySet.delete({'code': str(code)})
        CreditProccess.find_and_save_credit_request(code)
        return "Credit request {} migrate".format(code)

