import math
from app.core.common.enums import CreditLineStatus
from app.core.common.infraestructure.queryset import PaymentsQuerySet


def get_disbursement_payments(disbursement: object) -> object:
    query_payments = {
        'disbursement_id': str(disbursement.id)
    }
    payments = PaymentsQuerySet.find_all(query_payments, not_order=True)

    return payments


def get_capital_paid(payments: object) -> float:
    capital_paid = 0
    if payments:
        capital_paid = sum(float(pay['capital']) for pay in payments)
    return capital_paid


def check_ordinary_or_rotative_credit(allow_capital_reuse: bool,
                                      balance: float,
                                      amount_enabled: float,
                                      update_credit_line: dict
                                      ) -> dict:
    """[summary]

    Args:
        allow_capital_reuse (bool): [rotary credit or not]
        balance (float): [credit balance]
        amount_enabled (float): [enabled amount of the line]
        update_credit_line (dict): [information to update the line]

    Returns:
        dict: [information to update the line]
    """

    if allow_capital_reuse:
        update_credit_line['amount_enabled'] = math.ceil(amount_enabled)
    elif balance < 2:
        update_credit_line['state'] = CreditLineStatus.PAID.value
        update_credit_line['is_active'] = False

    return update_credit_line
