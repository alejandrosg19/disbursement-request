from os import environ
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet,
    ContactQuerySet,
    DisbursementQuerySet,
)
from app.core.common.enums import ResourcesCalculator
from app.core.common.calculate_process import CalculateProcess
from app.core.common.exceptions import ContactNotFound, InstallmentsNotMatch
from app.core.common.utils import (
    parse_date,
    long_date,
    short_date
)


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        data = kwargs.get('data')
        product = kwargs.get('product')
        params = kwargs.get('params', {})

        contact = ContactQuerySet.find({'id': disbursement['contact_id']})
        if contact is None:
            raise ContactNotFound(disbursement['contact_id'])

        validate_quotas = True if 'validate_quotas' in params else False
        if validate_quotas and disbursement['quotas']:
            return disbursement

        disbursement = Service._update_disbursement_start_date(
            data, disbursement['id'], disbursement['request_date'])

        calculations_config = ProductsQuerySet.get_calculation_config(product)
        specific_date = (
            short_date(data['startDate'])
            if 'startDate' in data
            else None
        )
        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement,
            specific_date=specific_date,
            use_payment_plan_url=environ.get("PAYMENT_PLAN", True),
            endpoint=ResourcesCalculator.PAYMENT_PLAN.value,
        )

        _ = calculate_instance.process()
        quotas = calculate_instance.get_quotas(formatted=True)
        if len(quotas) != int(disbursement['periods']):
            raise InstallmentsNotMatch
        return Service._update_disbursement_quotas(quotas, disbursement['id'])

    @staticmethod
    def _update_disbursement_start_date(data, disbursement_id, req_date):
        plan_start_date = (
            parse_date(long_date(data['startDate'])).isoformat()
            if 'startDate' in data
            else req_date
        )

        data_to_update = {
            'plan_start_date': plan_start_date
        }

        return DisbursementQuerySet.update(
            {'id': disbursement_id}, data_to_update
        )

    @staticmethod
    def _update_disbursement_quotas(quotas, disbursement_id):
        plan_finish_date = quotas[-1]['payment_date']

        data_to_update = {
            'quotas': quotas,
            'plan_finish_date': plan_finish_date
        }
        return DisbursementQuerySet.update(
            {'id': disbursement_id}, data_to_update
        )
