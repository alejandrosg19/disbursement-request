from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet
    )
from app.core.common.exceptions import (
    CreditLineNotFound,
    DisbursementNotFound
    )


class release_capital:
    @staticmethod
    def release(credit_line_id):
        credit_line = release_capital \
            .get_credit_line(credit_line_id)
        active_disbursements = release_capital \
            .get_active_disbursements(credit_line)

        total_capital = 0
        paid_capital = 0
        at_least_one_is_late = False
        late_quota = None

        for disbursements in active_disbursements:
            total_capital += disbursements.principal
            print(disbursements.uuid)

        return total_capital

    @staticmethod
    def get_credit_line(credit_line_id):
        query_credit_line = {
            'uuid': credit_line_id,
            'is_active': True
        }
        credit_line = CreditLinesQuerySet.get_by_line(query_credit_line)

        if not credit_line:
            raise CreditLineNotFound

        return credit_line

    @staticmethod
    def get_active_disbursements(credit_line):
        query_active_disbursements = {
            'credit_line_id': credit_line.uuid,
            'is_active': True
        }

        active_disbursements = DisbursementQuerySet \
            .find_all(query_active_disbursements)

        if not active_disbursements:
            raise DisbursementNotFound

        return active_disbursements
