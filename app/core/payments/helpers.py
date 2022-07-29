import json
from bson.objectid import ObjectId
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet, CreditLinesQuerySet
)
from app.core.products.purchase.process import PurchaseProcess
from config import settings


def validate_disbursements_and_save_in_redis(credit_line_id: str):
    disbursements = DisbursementQuerySet.find_all(
        {'credit_line_id': credit_line_id}
    )
    if not len(disbursements) >= settings.MAXIMUM_NUMBER_OF_DISBURSEMENTS:
        return
    credit_line = CreditLinesQuerySet.find({
        "id": ObjectId(credit_line_id)
    })
    DisbursementHandler.get_disbursement({
        'contactId': disbursements[0]['contact_id'],
        'productId': disbursements[0]['product_id'],
        'params': {
                'validateRedis': False,
                'states': json.dumps(settings.STATES_TO_VALIDATE_IN_REDIS)}})
    PurchaseProcess.get_info(str(credit_line.uid), False)
