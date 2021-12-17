from app.core.common.infraestructure.queryset import DisbursementQuerySet


class PrepaidCharges():
    @staticmethod
    def get_commission_and_iva(disbursement: dict, constant: str) -> list:
        amount = disbursement['principal']

        constants = disbursement.get(
                        'calculator_config', []).get('constants', [])
        commission = constants.get(constant, [])

        if not commission:
            return (commission, None, None)

        commission_value = amount * (commission / 100)
        iva = constants.get('iva_constant', 0)

        return (commission, commission_value, iva)

    @staticmethod
    def get_microcredit_commission(disbursement: dict) -> list:
        commission, commission_value, iva = PrepaidCharges.get_commission_and_iva(
            disbursement,
            'comision_microcredito_constant'
        )

        if not commission:
            return commission

        microcredit_commision = {
            'name': 'COMISION_MICROCREDITO',
            'value': commission,
            'amount':  commission_value,
            'description': 'Comisión microcrédito',
            'code': 'MICROCREDIT_COMMISSION'
        }

        if iva:
            total_taxes = commission_value * iva
            data_taxes = [
                {
                    'code': 'MICROCREDIT_COMMISSION_IVA',
                    'name': 'COMISION_MICROCREDITO_IVA',
                    'tax': iva,
                    'val': total_taxes
                }
            ]

            microcredit_commision['total_taxes'] = total_taxes
            microcredit_commision['taxes'] = data_taxes

        else:
            microcredit_commision['total_taxes'] = 0

        return microcredit_commision

    @staticmethod
    def get_aliatu_commission(disbursement: dict) -> list:
        commission, commission_value, iva = PrepaidCharges.get_commission_and_iva(
            disbursement,
            'comision_microcredito_constant'
        )

        if not commission:
            return commission

        aliatu_commission = {
            'name': 'COMISION_ALIATU',
            'value': commission,
            'amount': commission_value,
            'description': 'Comisión aliatu',
            'code': 'ALIATU_COMMISSION',
        }

        if iva:
            total_taxes = commission_value * iva
            data_taxes = [
                {
                    'code': 'ALIATU_COMMISSION_IVA',
                    'name': 'COMISION_ALIATU_IVA',
                    'tax': iva,
                    'val': commission_value * iva,
                }
            ]

            aliatu_commission['total_taxes'] = total_taxes
            aliatu_commission['taxes'] = data_taxes

        else:
            aliatu_commission['total_taxes'] = 0

        return aliatu_commission

    @staticmethod
    def get_fng_commission(disbursement: dict, charges: dict = {}) -> list:
        amount = disbursement['principal']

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
