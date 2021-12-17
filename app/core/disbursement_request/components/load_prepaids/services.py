from app.core.common.utils import format_mongo_object
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.disbursement_request.prepaid_charges import PrepaidCharges


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement_model = kwargs.get('disbursement')
        disbursement = format_mongo_object(disbursement_model)

        microcredit_commission = (
            PrepaidCharges.get_microcredit_commission(disbursement)
        )
        aliatu_commission = PrepaidCharges.get_aliatu_commission(disbursement)
        # fng commision should be go last because
        # the principal amount could be modified
        fng_commission = PrepaidCharges.get_fng_commission(disbursement)

        array_merge = []
        array_merge.append(fng_commission)
        array_merge.append(microcredit_commission)
        array_merge.append(aliatu_commission)

        for charge in array_merge:
            if not charge:
                continue

            charge['scope'] = 'prepaid'
            charge['binded_to'] = None
            charge['meta_info'] = None
            DisbursementHandler.create_or_update_prepaid(
                {
                    'contactId': disbursement['contact_id'],
                    'disbursedId': disbursement['uuid'],
                    'optional_keys': ['amount', 'total_taxes', 'taxes']
                },
                charge
            )

        return disbursement_model
