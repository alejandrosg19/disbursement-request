from enum import Enum, unique


@unique
class DisbursementStatus(Enum):
    """Class for enums of disbursement status"""

    INIT = "disbursement-request-init"
    FULFILLED = "disbursement-request-fulfilled"
    EXPIRED = "disbursement-request-expired"
    REJECTED_BY_LINERU = "disbursement-request-rejected-by-lineru"
    REJECTED_BY_CLIENT = "disbursement-request-rejected-by-client"
    APPROVED = "disbursement-request-approved"
    REJECTED = "disbursement-request-rejected"
    CONTRACT_CANCELLED = "disbursement-request-contract-cancelled"
    CONTRACT_SIGN = 'disbursement-request-contract-sign'
    COMPLETED = "disbursement-request-completed"
    PAID = "disbursement-request-paid"
    BANK_REJECTED = "disbursement-request-bank-rejected"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, DisbursementStatus))


@unique
class CreditLineStatus(Enum):
    """Class for enums of credit line status"""

    ALLOWED = "allowed"
    LATE = "late"
    PENALIZED = "penalized"
    PAID = "paid"
    REJECTED = "rejected"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, CreditLineStatus))
