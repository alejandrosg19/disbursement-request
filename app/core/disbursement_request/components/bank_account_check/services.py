# from app.core.common.utils import format_mongo_object
# from app.core.common.exceptions import BankInformationNotFound
# from app.core.common.infraestructure.queryset import (
#     CreditLinesQuerySet,
#     CreditRequestQuerySet,
#     DisbursementQuerySet
# )


class Service:
    @staticmethod
    def run(**kwards):
        return kwards['disbursement']

        # disbursement = kwards.get('disbursement')
        # if not disbursement.contact_bank:
        #     raise BankInformationNotFound
        # credit_line = CreditLinesQuerySet.find(
        #     {'id': disbursement['credit_line_id']})
        # format_mongo_object(CreditRequestQuerySet.find(
        #     {'code': credit_line.credit_request_id}))

        # # TODO pending update: _________________________
        # # -Consult URL that returns destination accounts
        # # -Search for original account__________________

        # query = {
        #     'id': disbursement['id']
        # }
        # data_to_update = {
        #     'contact_bank': ""
        # }
        # return DisbursementQuerySet.update(query, data_to_update)
