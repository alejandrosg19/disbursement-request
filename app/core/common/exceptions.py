class ContactNotFound(Exception):
    def __init__(self, contact_id=""):
        self.code = 100
        self.message = f'Contact {contact_id} not found'


class ProductNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = 'product not found'


class DisbursementNotFound(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'disbursement not found'


class DisbursementNotBelong(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'disbursement does not belong to this contact'


class CreditLineExist(Exception):
    def __init__(self):
        self.code = 400
        self.message = "credit line already exist"


class InvalidAmount(Exception):
    def __init__(self):
        self.code = 414
        self.message = "invalid amount, less than zero or invalid format"


class InvalidQuotas(Exception):
    def __init__(self):
        self.code = 402
        self.message = "invalid number of quotas, check product configuration"


class FutureDatedDisbursement(Exception):
    def __init__(self):
        self.code = 402
        self.message = ("The disbursement date cannot be greater "
                        "than the current date")


class DisbursementDatePriorOneAlreadyActive(Exception):
    def __init__(self):
        self.code = 402
        self.message = ("It is not possible to create a disbursement with"
                        "an earlier date than one already registered")


class CreditLineNotFound(Exception):
    def __init__(self, line: str = ''):
        self.code = 403
        self.message = f"credit line not found {line}"


class CreditRequestNotFound(Exception):
    def __init__(self, code=""):
        self.code = 403
        self.message = f"credit request {code} not found"


class UidIncorrect(Exception):
    def __init__(self):
        self.code = 4004
        self.message = "incorrect uid number"


class NotNumericUid(Exception):
    def __init__(self):
        self.code = 4005
        self.message = ("wrong uid number, must not "
                        "have alphanumeric characters")


class CreditLineBlocked(Exception):
    def __init__(self):
        self.code = 405
        self.message = "credit line is blocked"


class CreditLineNotActive(Exception):
    def __init__(self):
        self.code = 406
        self.message = "credit line is not active"


class BlockingState(Exception):
    def __init__(self, concept):
        self.code = 4006
        self.message = f"Contact has the product {concept}"


class PaymentDayInvalid(Exception):
    def __init__(self):
        self.code = 407
        self.message = "payment day is invalid"


class InvalidAmountAllowed(Exception):
    def __init__(self):
        self.code = 408
        self.message = "invalid amount, check product configuration"


class InvalidBase(Exception):
    def __init__(self):
        self.code = 409
        self.message = 'base amount is invalid'


class BalanceNotZero(Exception):
    def __init__(self):
        self.code = 410
        self.message = 'there is still a balance on the credit line'


class DataRequredBank(Exception):
    def __init__(self):
        self.code = 404
        self.message = "requires all the information to create an account"


class DisbursementState(Exception):
    def __init__(self, state):
        self.code = 412
        self.message = f'The disbursement is in status {state}'


class KeysNotMatch(Exception):
    def __init__(self):
        self.code = 413
        self.message = 'The data keys does not match with any key '
        'of the application product version'


class IncorrectAmount(Exception):
    def __init__(self, value):
        self.code = 2002
        self.message = f'Can not create an application with value {value}'


class InsufficientFunds(Exception):
    def __init__(self):
        self.code = 2001
        self.message = "no credit"


class IncorrectNumberPeriods(Exception):
    def __init__(self, value):
        self.code = 416
        self.message = f"Number of periods can not be {value}"


class IncorrectRequestPeriods(Exception):
    def __init__(self, value):
        self.code = 416
        self.message = f"Number of periods can not be {value}"


class DataRequiredBank(Exception):
    def __init__(self):
        self.code = 404
        self.message = "require all the information to create an account"


class ScopeNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = 'No scope were sent or not allowed'


class DataRequredPrepaid(Exception):
    def __init__(self):
        self.code = 404
        self.message = "require all the information to store data prepaid"


class CompanyNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = "company not found"


class UserIdRequired(Exception):
    def __init__(self):
        self.code = 400
        self.message = "set an user id"


class ProductConfigNotFound(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'product config not found'


class CalculatorError(Exception):
    def __init__(self, error=""):
        self.code = 400
        self.message = f'Error in Calculator {error}'


class DisbursementNotAllowForgiven(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'The disbursement state is not allowed to be forgiven'


class ExceedsAllowedForgiven(Exception):
    def __init__(self, amount_enabled="", amount_requested=""):
        self.code = 400
        self.message = f'The value {amount_requested} exceeds the max allowed {amount_enabled}'


class PaymentRequestNotFound(Exception):
    def __init__(self):
        self.code = 407
        self.message = "payment requests not found"


class PaymentsNotFound(Exception):
    def __init__(self, value):
        self.code = 407
        self.message = (
            f"payments not found for payment_request_id: {value}"
        )


class DisbursementIdInvalid(Exception):
    def __init__(self):
        self.code = 300
        self.message = 'invalid disbursements id'


class DataRequredContact(Exception):
    def __init__(self):
        self.code = 404
        self.message = "requires all the information to create a contact"


class InvalidEmail(Exception):
    def __init__(self):
        self.code = 404
        self.message = "email invalid"


class GeneralsDocsTypeNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = "generals docs type not found"


class EmailAlreadyRegistered(Exception):
    def __init__(self):
        self.code = 404
        self.message = "email is already registered"


class CompanyIdInvalid(Exception):
    def __init__(self):
        self.code = 300
        self.message = 'invalid company id'


class ErrorPaymentRequestCalculate(Exception):
    def __init__(self, value):
        self.code = 4008
        self.message = f"Payment \
        request #{value} was not possible to calculate"


class NotFileProof(Exception):
    def __init__(self):
        self.code = 404
        self.message = "Please set a file with key name proof"


class BankInformationNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = "Bank information required"


class EmptyFieldsInBankInformation(Exception):
    def __init__(self, fields):
        self.code = 404
        self.message = (f"The following fields '{fields}' are empty "
                        "in the disbursement bank information")


class NoBankInformation(Exception):
    def __init__(self):
        self.code = 404
        self.message = "Bank information was not found"


class StatusClipNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = "Status clip not found"


class NotDataProducts(Exception):
    def __init__(self, flag=''):
        self.code = 404
        self.message = f"No product information {flag}"


class NotDataCreditRequest(Exception):
    def __init__(self):
        self.code = 404
        self.message = "No credit_request information"


class ProductMissingFlags(Exception):
    def __init__(self, flag):
        self.code = 404
        self.message = f"Product missing flag {flag}"


class URLNotFound(Exception):
    def __init__(self, flag):
        self.code = 404
        self.message = f"URL {flag} not found"


class AppOrUrlsNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = "application or urls not found"


class InvalidOtp(Exception):
    def __init__(self):
        self.code = 1001
        self.message = "invalid_code"


class DataOtpNotFound(Exception):
    def __init__(self, code):
        self.code = 1001
        self.message = f"Info from otp {code} not found"


class OtpTypeNotFound(Exception):
    def __init__(self):
        self.code = 1001
        self.message = "Otp type not allowed"


class CouldNotUpdateOtp(Exception):
    def __init__(self, code):
        self.code = 1001
        self.message = f"Could not update otp code {code}"


class NotDisbursementWithCodeOTP(Exception):
    def __init__(self):
        self.code = 400
        self.message = ("No disbursement was found with that OTP"
                        " code created in the last minutes")


class ProductsReturnNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = "Not found products to return"


class CreditRequestMissingTransitions(Exception):
    def __init__(self, credit_request):
        self.code = 4007
        self.message = f"Credit request {credit_request} "\
            "missing automatic_transitions"


class ProductNotBelongUuidCompany(Exception):
    def __init__(self):
        self.code = 415
        self.message = ("The product does not belong "
                        "to the company with the uuid sent")


class MissingParametersToCreateCreditLine(Exception):
    def __init__(self, missing_parameter):
        self.code = 415
        self.message = (f"The following parameter '{missing_parameter}' "
                        "is required to create the credit line")


class InvalidFormatDate(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'does not match format %Y-%m-%d %H:%M:%S'


class GeneralMissingParameter(Exception):
    def __init__(self, field):
        self.code = 2003
        self.message = f'{field} not found'


class ExternalProductNotFound(Exception):
    def __init__(self, reference):
        self.code = 2003
        self.message = (
            f'Product with reference {reference} not '
            'found or is it in a returned state')


class ExternalProductNotAllowedReturn(Exception):
    def __init__(self, reference):
        self.code = 2003
        self.message = (
            f'product with reference {reference} exceeds '
            'the maximum number of items to return'
        )


class ReverseAlreadyApplied(Exception):
    def __init__(self, reference):
        self.code = 404
        self.message = f"The reverse {reference} has already been applied"


class ReverseNotFound(Exception):
    def __init__(self, reference):
        self.code = 404
        self.message = f"Reverse {reference} was not found"


class ReverseNotLast(Exception):
    def __init__(self, reference):
        self.code = 404
        self.message = f"Reverse {reference} is not the last reverse available"


class DateCombinationError(Exception):
    def __init__(self):
        self.code = 404
        self.message = "Cannot combine exact_date with date_from or date_to"


class RangeNeeded(Exception):
    def __init__(self):
        self.code = 404
        self.message = "Range date_from and date_to is needed"


class QueryRequiredParams(Exception):
    def __init__(self):
        self.code = 404
        self.message = "required contact_id, product_uuid,"\
            " credit_line_uid or disbursement_number"


class AmountReturnedExceeds(Exception):
    def __init__(self):
        self.code = 2004
        self.message = 'The amount to be returned exceeds the maximum of the purchase'


class CreditUpdateRequestNotFound(Exception):
    def __init__(self, uid):
        self.code = 411
        self.message = f"request update {uid} in pending not found"


class ErrorGeneratingPdf(Exception):
    def __init__(self, err):
        self.code = 2004
        self.message = f'Error generating pdf: {err}'


class NameOfHtmlNotFound(Exception):
    def __init__(self):
        self.code = 2004
        self.message = "Html name not found to render to convert to pdf"


class CreditUpdateRequestNotAllowed(Exception):
    def __init__(self):
        self.code = 411
        self.message = "can only be applied to credit rotatives"


class UpdateRequestTypeInvalid(Exception):
    def __init__(self):
        self.code = 411
        self.message = "Request has invalide type"


class MissingInfoBankAccount(Exception):
    def __init__(self, doc, url):
        self.code = 400
        self.message = 'account number: {} not found in: {}'.format(
            doc,
            url
        )


class AmountReturnedNegative(Exception):
    def __init__(self):
        self.code = 2004
        self.message = 'The amount to be returned cant be negative'


class PurchaseNotAllowed(Exception):
    def __init__(self):
        self.code = 2005
        self.message = "The amount of the purchase must be exactly equal to that available on the credit line"


class PaymentNotFound(Exception):
    def __init__(self, value):
        self.code = 2006
        self.message = (
            f"payments not found data: {value}"
        )


class AmortizedPaymentAlreadyExists(Exception):
    def __init__(self):
        self.code = 2007
        self.message = "The payment cannot be deleted, because it is not the last amortized"


class NotOrdinaryProduct(Exception):
    def __init__(self):
        self.code = 2008
        self.message = 'Not an ordinary product'


class PaymentNotProcessedForInactiveDisbursements(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'Payment cannot be applied, no active disbursements'


class DataRequredContactOrCredit(Exception):
    def __init__(self):
        self.code = 404
        self.message = "require contact_id or credit_line_uid"


class TotalPaymentsError(Exception):
    def __init__(self, enable, total_payments):
        self.code = 403
        self.message = f"credit line enable: {enable} sum total payments {total_payments}"


class NoDataReceivedToUpdate(Exception):
    def __init__(self):
        self.code = 400
        self.message = "no data received to update"


class ThereAreNoActiveLines(Exception):
    def __init__(self, code):
        self.code = 400
        self.message = f"There are no active lines for this credit request: {code}"


class UpdateRequestPending(Exception):
    def __init__(self, code):
        self.code = 400
        self.message = f"There is an update request in pending status for this credit application: {code}"


class AddingMoreConstantsIsNotAllowed(Exception):
    def __init__(self, constant):
        self.code = 400
        self.message = (f"It is not allowed to add new constants ({constant}) to those already "
                        "previously configured in the credit application")


class UpdateRequestsNotFound(Exception):
    def __init__(self):
        self.code = 400
        self.message = "Request update not found"


class NoStatusReceived(Exception):
    def __init__(self):
        self.code = 400
        self.message = "no status received"


class UpdateRequestNotFound(Exception):
    def __init__(self):
        self.code = 400
        self.message = "Update request not found"


class UpdateRequestNotPendingDStatus(Exception):
    def __init__(self, status):
        self.code = 400
        self.message = f"Update request is already in status {status}"


class StatusNotAllowedForUpdateRequest(Exception):
    def __init__(self, state, list_states):
        self.code = 400
        self.message = f"The state [{state}] is not part of the valid states {list_states}"


class CalculatorObjectNotFound(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'calculator object not found'


class PaymentConfNotFound(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'payment configuration not found'


class ProductURLNotFound(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'product URL not found'


class TemplateNotFound(Exception):
    def __init__(self, id):
        self.code = 400
        self.message = f'template {id} not found'


class NotCurrentPayment(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'Not current payment'


class NotQuotaSaved(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'Not quotas saved'


class QueryNotPermitted(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'Query not permitted'


class InfoRequired(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'disbursements and quotas required'


class Accessdenied(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'You have to provide email and sd to carry out this action'


class CalculatorVersionNotBelongToLine(Exception):
    def __init__(self):
        self.code = 400
        self.message = ('The calculator version to which the product of the '
                        'line to be paid refers does not correspond to this end point')


class InstallmentsNotMatch(Exception):
    def __init__(self):
        self.code = 400
        self.message = ('The number of installments does not match'
                        ' the one configured in the disbursement')


class AppRequired(Exception):
    def __init__(self, app):
        self.code = 411
        self.message = f"Type of app {app} not found"


class AppNotFound(Exception):
    def __init__(self, app, app_type):
        self.code = 411
        self.message = f"app {app} type {app_type} not found"


class CacualtorUpdateError(Exception):
    def __init__(self, error):
        self.code = 416
        self.message = f"Calcualtor error: {error}"


class CodesNotFound(Exception):
    def __init__(self, product):
        self.code = 411
        self.message = f"apps for product {product} not found"
