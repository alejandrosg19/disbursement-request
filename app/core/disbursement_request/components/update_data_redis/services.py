import json
from config import settings
from app.core.disbursement_request.handlers import DisbursementHandler


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        DisbursementHandler.get_disbursement({
            'contactId': disbursement['contact_id'],
            'productId': disbursement['product_id'],
            'params': {
                'validateRedis': False,
                'states': json.dumps(settings.STATES_TO_VALIDATE_IN_REDIS),
                'withCalculations': False}})

        return disbursement
