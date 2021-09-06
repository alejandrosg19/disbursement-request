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

        # TODO Pending update to new service that returns
        # the contact's source account. _________________

        disbursement = kwards.get('disbursement')
        if 'contact_bank' in disbursement and disbursement['contact_bank']:
            return

        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement['credit_line_id']})
        credit_request = format_mongo_object(CreditRequestQuerySet.find(
            {'code': credit_line.credit_request_id}))

        if not ('contact_bank' in credit_request
                and credit_request['contact_bank']):
            raise NoBankInformation

        query = {
            'id': disbursement['id']
        }
        data_to_update = {
            'contact_bank': credit_request['contact_bank']
        }
        return DisbursementQuerySet.update(query, data_to_update)
