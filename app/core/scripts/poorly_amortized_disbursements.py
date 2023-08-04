import json
from config import logger
from celery import shared_task
from app.core.common.enums import DisbursementStatus
from app.core.common.helpers import get_base_records
from app.core.common.calculate_process import CalculateProcess
from app.core.common.utils import get_now, meta_date, bytes_to_json
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    PaymentsQuerySet,
    ProductsQuerySet
)


@shared_task
def get_poorly_amortized_disbursements():
    disbursements_actives = DisbursementQuerySet.find_all({
        "flow_state": DisbursementStatus.DISBURSED.value,
        "is_active": True
    })

    logger.info("task poorly_amortized_disbursements amount of disbursements: {}".format(
        len(disbursements_actives)
    ))

    erroneous_disbursements = []
    data = {}
    for disbursement in disbursements_actives:
        contact, product, _ = get_base_records({
            "contactId": disbursement['contact_id'],
            "productId": disbursement['product_id']
        })
        payments = PaymentsQuerySet.find_all({
            'disbursement_id': str(disbursement.id)
        })

        if not payments:
            continue

        calculations_config = ProductsQuerySet.get_calculation_config(product)
        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement,
            specific_date=get_now(True)
        )
        _ = calculate_instance.process()
        payments_in_calculator = calculate_instance.payments()

        list_payments_for_disbursed, actual_debt_disbursement = get_payments_by_disbursement(
            payments,
            payments_in_calculator
        )

        if not list_payments_for_disbursed:
            continue

        data = {
            "uid_disbursement": disbursement['uid'],
            "id_disbursement": str(disbursement['id']),
            "disbursement_created_at": meta_date(disbursement['created_at']),
            "contact": disbursement['contact_id'],
            "product": disbursement['product_id'],
            "credit_line": disbursement['credit_line_id'],
            "debt": actual_debt_disbursement,
            "payments": list_payments_for_disbursed
        }
        erroneous_disbursements.append(data)

    logger.info("publishing poorly amortized disbursements: {}".format(
        json.dumps(erroneous_disbursements)
    ))

    return erroneous_disbursements


def get_payments_by_disbursement(payments: list, payments_in_calculator: dict):
    list_payments_for_disbursed = []
    actual_debt_disbursement = 0
    for pay in payments:
        data_payment_calculator = payments_in_calculator.get(pay['uuid'], None)

        if not data_payment_calculator:
            continue

        balance_payment_calculator = data_payment_calculator.get('daypay', 0).get('total')
        meta_calculate = PaymentsQuerySet.get_meta(pay['meta_calculate'])
        meta_calculate = bytes_to_json(meta_calculate)
        balance_pay = (meta_calculate['todayToPay']['total']
                       if 'total' in meta_calculate['todayToPay'] else 0)

        if balance_pay == 0:
            logger.error("payment {} doesn't have total in todayToPay of meta_calculate".format(
                pay['id']
            ))
            continue

        if balance_payment_calculator != balance_pay:
            actual_debt_pay = balance_payment_calculator - balance_pay
            data_payment = {
                "id": pay['id'],
                'pay_at': str(pay['date_at']),
                'amount': round(float(pay['original_amount']), 2),
                'capital': round(float(pay['capital']), 2),
                'total_charges': round(float(pay['total_charges']), 2),
                'debt_pay': actual_debt_pay
            }
            actual_debt_disbursement += actual_debt_pay
            list_payments_for_disbursed.append(data_payment)

    return list_payments_for_disbursed, actual_debt_disbursement
