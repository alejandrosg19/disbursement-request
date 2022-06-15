from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.queryset import DisbursementQuerySet
from config import settings


def validate_disbursements_and_save_in_redis(credit_line_id: str):
    disbursements = DisbursementQuerySet.find_all(
        {'credit_line_id': credit_line_id}
    )
    if not len(disbursements) >= settings.MAXIMUM_NUMBER_OF_DISBURSEMENTS:
        return

    DisbursementHandler.get_disbursement({
        'contactId': disbursements[0]['contact_id'],
        'productId': disbursements[0]['product_id'],
        'params': {'validateRedis': False}})
