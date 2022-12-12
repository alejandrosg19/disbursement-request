from app.core.common.infraestructure.queryset import CreditLinesQuerySet
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.disbursement_request.tasks import debt_storage_call


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        DisbursementHandler.clean_data_of_line_in_redis(
            disbursement['credit_line_id'])
        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement['credit_line_id']})
        debt_storage_call.delay(credit_line.uid)

        return disbursement
