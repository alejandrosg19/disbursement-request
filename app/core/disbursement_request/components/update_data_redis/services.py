from app.core.common.infraestructure.queryset import CreditLinesQuerySet
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.products.purchase.process import PurchaseProcess


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        DisbursementHandler.clean_data_of_line_in_redis(disbursement['credit_line_id'])
        credit_line = CreditLinesQuerySet.find({'id': disbursement['credit_line_id']})
        # PurchaseProcess.get_info(credit_line.uid)

        return disbursement
