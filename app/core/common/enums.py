from enum import Enum, unique


@unique
class DisbursementStatus(Enum):
    """Class for enums of disbursement status"""

    INIT = "request-init"
    FULFILLED = "request-fulfilled"
    EXPIRED = "request-expired"
    REJECTED_BY_LINERU = "request-rejected-by-lineru"
    REJECTED_BY_CLIENT = "request-rejected-by-client"
    APPROVED = "request-approved"
    REJECTED = "request-rejected"
    CONTRACT_CANCELLED = "request-contract-cancelled"
    CONTRACT_SIGN = 'request-contract-sign'
    COMPLETED = "request-completed"
    PAID = "request-paid"
    DISBURSED = 'request-disbursed'
    REVERSED = 'request-reversed'
    BANK_REJECTED = "request-bank-rejected"
    READY_TO_DISBURSE = 'request-ready-to-disburse'
    REFINANCED = 'request-refinanced'
    REFILL = 'request-refill'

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
    REFINANCED = "refinanced"
    REFILL = "refill"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, CreditLineStatus))


@unique
class CreditLinesRequestStatus(Enum):
    """Class for enums of credit line request status"""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, CreditLinesRequestStatus))


@unique
class CreditLinesRequestTypes(Enum):
    """Class for enums of credit line request type"""
    INCREASE = "increase"
    DECREASE = "decrease"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, CreditLinesRequestTypes))


@unique
class StatusToNotifyClip(Enum):
    """Class to identify the status that a clip should be reported"""

    pending = "pending"
    failure = "failure"
    success = "success"
    reversed = "reversed"
    payed = "payed"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, StatusToNotifyClip))


@unique
class ClipStates(Enum):
    """Class containing clip states"""

    IN_ANALYSIS = "IN_ANALYSIS"
    NOT_APPROVED = "NOT_APPROVED"
    APPROVED = "APPROVED"
    FOR_SIGN_OFF = "FOR_SIGN_OFF"
    SIGNED = "SIGNED"
    SENT_TO_DISBURSEMENT = "SENT_TO_DISBURSEMENT"
    DISBURSED = "DISBURSED"
    DISBURSED_FAILED = "DISBURSED_FAILED"
    RETURNED = "RETURNED"
    CANCELED = "CANCELED",
    PAYED = "PAYED"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, ClipStates))


@unique
class OtpTypes(Enum):
    """Class for enums of otp types"""

    CREDIT = "credit"
    RETURN = "return"
    USED = "used"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, OtpTypes))


@unique
class PurchaseProcessStatusResponse(Enum):
    """Class for enums of disbursement status"""

    APPROVED = "approved"
    PROCESSING = "processing payment"
    REVERSED_PAYMENT = "reversed payment"
    REJECTED = "rejected"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, PurchaseProcessStatusResponse))


@unique
class PurchaseProcessStatusCodeResponse(Enum):
    """Class for enums of disbursement status"""

    APPROVED = 2000
    NO_CREDIT = 2001
    REJECTED = 2003

    @staticmethod
    def values():
        return list(map(lambda e: e.value, PurchaseProcessStatusCodeResponse))


@unique
class OtpStatusCodeResponse(Enum):
    """Class for enums of disbursement status"""

    VALIDE_CODE = "1000"
    INVALID_CODE = "1001"
    INACTIVE_CUSTOMER = "1002 "

    @staticmethod
    def values():
        return list(map(lambda e: e.value, OtpStatusCodeResponse))


@unique
class NotificationType(Enum):
    """Class for enums of disbursement status"""
    EMAIL_DISBURSEMENT_PROCESS = "email_disbursement_in_process"
    EMAIL_QUOTA_INCREASE_APPROVED = "email_quota_increase_approved"
    EMAIL_SUCCESSFULL_PURCHASE = "email_successful_purchase"
    EMAIL_SUCCESSFULL_PURCHASES = "email_successful_purchases"
    EMAIL_FAILED_PURCHASE = "email_failed_purchase"
    EMAIL_PARTIAL_REFUND = "email_partial_refund"
    EMAIL_CREDIT_LINE_CREATED = "email_credit_line_created"
    EMAIL_FULL_REFUND = "email_full_refund"
    SUCCESSFULL_PAYMENT_CREDIT_LINE = "success_payment_credit_line"

    SMS_SUCCESSFUL_PURCHASE = "sms_successful_purchase"
    SMS_PARTIAL_REFUND = "sms_partial_refund"
    SMS_FULL_REFUND = "sms_full_refund"

    SLACK_DUSBURSEMENT_PROCESS = "slack_disbursement_in_process"

    WEBHOOK_DISBURSEMENT_DISBURSED = "webhook_disbursement_disbursed"
    WEBHOOK_CREDIT_LINE_CREATION = "webhook_credit_line_creation"

    ALERT_CREDIT_CREATED = "alert_profile_credit_create"

    BILLING_PAYMENT = "billing_payment"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, NotificationType))


@unique
class TypesCredit(Enum):
    """Class for enums of disbursement status"""
    ORDINARY = "ordinario"
    ROTATIVO = "rotativo"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, TypesCredit))


class CreditLinesRequestsType(str, Enum):
    INCREASE = "increase"
    INCREASE_ES = "Aumento"

    DECREASE = "decrease"
    DECREASE_ES = "Decremento"


@unique
class ReferenceTypes(Enum):
    """Class for enums of disbursement status"""

    PAYMENT = "Modules\\Payment\\Entities\\PaymentModel"
    CREDIT_ARREARS = "Modules\\CoreBanking\\Entities\\ApplicationQuotasModel"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, ReferenceTypes))


@unique
class UpdateCreditRequestTypes(Enum):
    """Class for enums of request update credit_request status"""

    ACCEPTED = "request-accepted"
    REJECTED = "request-rejected"
    PENDING = "request-pending"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, UpdateCreditRequestTypes))


@unique
class CreditLinesArrearTypes(Enum):
    """Class for enums of credit lines arrear status"""

    PENDING = "pending"
    ERROR = "error"
    PROCESSED = "processed"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, UpdateCreditRequestTypes))


@unique
class VersionsCalculator(Enum):
    """Class for enums of credit line status"""

    DEFAULT = "default"
    MOVISTAR = "movistar"
    LINERU_LITE = "demo"
    WALDOS_MOTOS = "waldos_motos"
    PLURALL = "plurall"
    CREDITOO = "creditoo"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, VersionsCalculator))


@unique
class ResourcesCalculator(Enum):
    """Class for enums of credit line status"""

    DEBIT = "debt"
    PAYMENT_PLAN = "payment_plan"
    REVERSE_PAYMENT = "reverse_payment"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, ResourcesCalculator))


@unique
class NotifyTemplatesName(Enum):
    """Class for enums of disbursement status"""

    """Class for enums of credit line status"""

    CREDIT_READY_TO_USE = "credit_ready_to_use_notify"
    CUT_DAY_WHITOUT_DEBT = "cut_day_whitout_debt_notify"
    CUT_DAY_DEBT = "cut_day_debt_notify"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, NotifyTemplatesName))


@unique
class ReleaseCapital(Enum):
    """Class for enums of collection release capital status"""

    PENDING = "pending"
    ERROR = "error"
    PROCESSED = "processed"

    @staticmethod
    def values():
        return list(map(lambda e: e.value, UpdateCreditRequestTypes))
