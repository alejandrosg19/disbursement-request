from app.core.common.helpers import get_base_records
from app.core.common.utils import format_mongo_object
from app.core.common.infraestructure.queryset import DisbursementQuerySet


class PrepaidCharges():
    @staticmethod
    def get_prepaid_config(product_id: str):
        _, product, _ = get_base_records({'productId': product_id})
        product = format_mongo_object(product)

        if not product:
            return {}

        return product.get('calculator_config', {}).get('charges_prepaid', {})

    @staticmethod
    def get_all_commission(disbursement: dict) -> list:
        amount = float(disbursement['principal'])

        charges_prepaid = PrepaidCharges.get_prepaid_config(
            disbursement['product_id']
        )

        if not charges_prepaid:
            return charges_prepaid

        update_prepaids = []
        for charge in charges_prepaid:
            type_prepaid = charge['type']
            has_taxes = charge['taxes']
            charge_amount = 0

            if type_prepaid == 'percentage':
                value_comission = charge['value']
                charge_amount = amount * (value_comission / 100)
            elif type_prepaid == 'value':
                charge_amount = charge['value']

            charge['amount'] = charge_amount
            if not has_taxes:
                update_prepaids.append(charge)
                continue

            update_taxes = []
            total_taxes = 0
            for tax in charge['taxes']:
                type_tax = tax['type']

                if type_tax == 'percentage':
                    value_tax = tax['tax']
                    tax['val'] = charge_amount * (value_tax / 100)
                elif type_prepaid == 'value':
                    tax['val'] = tax['tax']

                total_taxes += tax['val']
                update_taxes.append(tax)

            charge['taxes'] = update_taxes
            charge['total_taxes'] = total_taxes
            update_prepaids.append(charge)

        return update_prepaids

    @staticmethod
    def get_fng_commission(disbursement: dict, charges: dict = {}) -> list:
        amount = float(disbursement['principal'])

        constants = disbursement.get(
            'calculator_config', []).get('constants', [])
        fng_type = constants.get('fng_type', [])
        fng_percentage = constants.get('fng_value', 0)
        fng_iva_percentage = constants.get('fng_iva_constant', 0)

        if not fng_type:
            return fng_type

        fng_value = amount * (fng_percentage / 100)
        fng_iva_value = fng_value * fng_iva_percentage

        fng_data = {
            'value': fng_percentage,
            'amount': fng_value,
        }
        fng_iva_data = {
            'tax': fng_iva_percentage,
            'amount': fng_iva_value,
        }

        extra = {}
        extra_iva = {}

        fng_type = fng_type.lower()

        if fng_type == 'anticipado':
            extra = {
                'name': 'FNG_ANTICIPADO',
                'description': 'Cobro anticipado de fng',
                'code': 'FNG_ANTICIPATED'
            }
            extra_iva = {
                'name': 'FNG_ANTICIPADO_IVA',
                'description': ('Valor del iva sobre el cobro'
                                'anticipado de fng'),
                'code': 'FNG_ANTICIPATED_IVA'
            }

        elif fng_type == 'financiado':
            extra = {
                'name': 'FNG_FINANCIADO',
                'description': 'Cobro financiado de fng',
                'code': 'FNG_FINANCED'
            }
            extra_iva = {
                'name': 'FNG_FINANCIADO_IVA',
                'description': ('Valor del iva sobre el cobro'
                                'financiado de fng'),
                'code': 'FNG_FINANCED_IVA'
            }

            DisbursementQuerySet.update(
                {'uuid': disbursement['uuid']},
                {'principal': amount + fng_value + fng_iva_value}
            )

        elif fng_type == 'subsidiado':
            extra = {
                'name': 'FNG_SUBSIDIADO',
                'description': 'Cobro subsidiado de fng',
                'code': 'FNG_SUBSIDIZED'
            }
            extra_iva = {
                'name': 'FNG_SUBSIDIADO_IVA',
                'description': ('Valor del iva sobre el '
                                'cobro subsidiado de fng'),
                'code': 'FNG_SUBSIDIZED_IVA'
            }

            fng_data['amount'] = 0

        elif fng_type == 'mensual':
            extra = {
                'name': 'FNG_MENSUAL',
                'description': 'Cobro mensual de fng',
                'code': 'FNG_MONTHLY'
            }
            extra_iva = {
                'name': 'FNG_MENSUAL_IVA',
                'description': ('Valor del iva sobre el'
                                'cobro mensual de fng'),
                'code': 'FNG_MONTHLY_IVA'
            }

            fng_charges = (
                charges.get('readableCharges', {})
                .get('charges', {})
                .get('fng', {})
            )
            fng_data['amount'] = fng_charges.get('value', None)
            fng_iva_data['amount'] = fng_charges.get('taxes', None)

        else:
            fng_data = {}

        if (fng_percentage and fng_data):
            fng_data.update(extra)

        if (fng_iva_percentage and fng_iva_data):
            fng_iva_data.update(extra_iva)
            fng_data['total_taxes'] = fng_iva_value
            fng_data['taxes'] = [fng_iva_data]
        else:
            fng_data['total_taxes'] = 0

        return fng_data
