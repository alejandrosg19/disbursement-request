from app.core.common.utils import format_mongo_object
from app.core.common.exceptions import NoBankInformation
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    DisbursementQuerySet
)


class Service:
    @staticmethod
    def run(**kwards):
        disbursement = kwards.get('disbursement')
        if 'contact_bank' in disbursement and disbursement['contact_bank']:
            return

        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement['credit_line_id']})
        credit_request = format_mongo_object(CreditRequestQuerySet.find(
            {'code': credit_line.credit_request_id}))

        # TODO pending update: _________________________
        # -Consult URL that returns destination accounts
        # -Search for original account__________________

        query = {
            'id': disbursement['id']
        }
        data_to_update = {
            'contact_bank': ""
        }
        return DisbursementQuerySet.update(query, data_to_update)
