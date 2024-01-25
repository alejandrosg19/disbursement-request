
class InvalidFormatDate(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'does not match format %Y-%m-%d %H:%M:%S'


class PaymentOtherThanDebt(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'The value of the payment must be the same as the debt'


class DisbursementHasNoDebtDate(Exception):
    def __init__(self, disbursement, date):
        self.code = 2003
        self.message = 'The disbursement {} to date {} does not have any debt'.format(
            disbursement,
            date)


class ErrorSendingPayment(Exception):
    def __init__(self, msg):
        self.code = 2003
        self.message = 'Error sending payment, calculator msg: {}'.format(msg)


class NotDisbursementsForPaymentRequest(Exception):
    def __init__(self, payment_id):
        self.code = 2003
        self.message = 'There are no disbursements for the payment request: {}'.format(
            payment_id
        )


class ErrorReversePayment(Exception):
    def __init__(self, msg):
        self.code = 2003
        self.message = 'Error reverse payment, calculator msg: {}'.format(msg)


class InactiveCreditLine(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'Inactive credit line'
