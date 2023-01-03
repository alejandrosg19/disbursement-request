import json
from app.core.common.utils import meta_date
from config import settings, logger
from app.core.common.enums import DisbursementStatus
from constants_and_utils.utils.helpers import recursive_get
from app.core.disbursement_request.helpers import get_capital_paid
from app.core.common.infraestructure.queryset import (
    PaymentsQuerySet,
    DisbursementQuerySet
)


def get_disbursements_payments_with_debt():
    disbursements = DisbursementQuerySet.find_all({
        "flow_state": DisbursementStatus.PAID.value,
        "is_active": False,
        "deleted_at": None
    })

    total_debt_capital = 0
    list_debt_disbursements = []
    balance_tolerance_value = float(recursive_get(
        settings.TOLERANCE_VALUES,
        'balanceTolerance'
    ))

    for disbursed in disbursements:
        payments = PaymentsQuerySet.find_all({
            "disbursement_id": str(disbursed["id"]),
            "deleted_at": None
        })
        capital_paid = get_capital_paid(payments)
        actual_debt_disbursement = float(disbursed['principal']) - (capital_paid + balance_tolerance_value)

        # If less than or equal to, the disbursement was paid
        if actual_debt_disbursement <= 0:
            continue

        total_debt_capital += actual_debt_disbursement
        add_disbursed = {
            "disbursement": disbursed['uid'],
            "disbursement_created_at": meta_date(disbursed['created_at']),
            "contact": disbursed['contact_id'],
            "product": disbursed['product_id'],
            "credit_line": disbursed['credit_line_id'],
            "debt": actual_debt_disbursement,
        }
        list_debt_disbursements.append(add_disbursed)

    data = {
        "list_disbursemens": list_debt_disbursements,
        "total_disbursements": len(list_debt_disbursements),
        "total debt": total_debt_capital
    }

    logger.info("publishing disbursements payments with debt: {}".format(
        json.dumps(data)
    ))

    return data
