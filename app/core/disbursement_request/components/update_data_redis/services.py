import json
from config import settings
from app.core.disbursement_request.handlers import DisbursementHandler


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        DisbursementHandler.clean_data_of_line_in_redis(disbursement['credit_line_id'])

        return disbursement
