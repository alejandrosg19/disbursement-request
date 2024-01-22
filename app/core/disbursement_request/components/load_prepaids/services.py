from app.core.common.utils import format_mongo_object
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.disbursement_request.prepaid_charges import PrepaidCharges
from app.core.common.infraestructure.queryset import DisbursementQuerySet


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')

        if not isinstance(disbursement, dict):
            disbursement = format_mongo_object(disbursement)

        total_comissions = 0
        all_comissions = PrepaidCharges.get_all_commission(disbursement)
        for comission in all_comissions:
            total_comissions += comission['total_taxes'] + comission['amount']

        # # fng commision should be go last because
        # # the principal amount could be modified
        fng_commission = PrepaidCharges.get_fng_commission(disbursement)
        if fng_commission:
            all_comissions.append(fng_commission)

        if not all_comissions:
            return disbursement

        for charge in all_comissions:
            if not charge or not charge['amount']:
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

        return DisbursementQuerySet.update(
            {'uuid': disbursement['uuid']},
            {'original_principal': float(disbursement['principal']) - total_comissions}
        )
