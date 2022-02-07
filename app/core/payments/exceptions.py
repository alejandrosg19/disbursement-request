class PaymentMethodNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = 'payment method not found'


class InvalidSignature(Exception):
    def __init__(self):
        self.code = 404
        self.message = 'payment signature is invalid'


class PaymentNotApproved(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'payment was not approved'


class PaymentRequestProcessDuplication(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'payment request was already calculated'


class PaymentRequestReferenceNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = 'payment request reference not found'


class ExtraInformationValidation(Exception):
    def __init__(self, value):
        self.code = 404
        self.message = (
            f"extra information validation error: {value}"
        )


class PreviousPaymentRequestsExist(Exception):
    def __init__(self):
        self.code = 404
        self.message = ("It is not possible to amortize a payment "
                        "with a date prior to an existing one")
