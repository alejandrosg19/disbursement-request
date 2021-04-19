from .views import HealthViews
from .views import ApplicationView
from .views import ApplicationPaymentPlanView
from .views import ApplicationTransitionView
from .views import CreditLineView
from .views import DisbursementPaymentView
from .views import DisbursementAmountToPayView
from .views import DisbursementBankInfoView
from .views import DisbursementPrepaidView
from .views import CompaniesDisbuersementsView
from .views import CompaniesDisbuersementsByStateView
from .views import DisbursementForgiveView


routes = {
    # health
    '/health': HealthViews(),

    # Contacts
    '/api/contacts/{contact_id}/disbursement'
    '/{disbursed_id}/change-state/{state}': ApplicationTransitionView(),

    '/api/contacts/{contact_id}/product/{product_id}/'
    'application': ApplicationView(),

    '/api/contacts/{contact_id}/disbursements/'
    'payments': DisbursementPaymentView(),

    '/api/contacts/{contact_id}/disbursement/{disbursed_id}/'
    'amount-to-pay': DisbursementAmountToPayView(),

    '/api/contacts/{contact_id}/disbursement/{disbursed_id}/'
    'bank-info': DisbursementBankInfoView(),

    '/api/contacts/{contact_id}/disbursement/{disbursed_id}/'
    'prepaid': DisbursementPrepaidView(),

    '/api/contacts/{contact_id}/disbursement/{disbursed_id}/'
    'forgive': DisbursementForgiveView(),

    # Credit line
    '/api/credit_line/client/{contact_id}': CreditLineView(),

    '/api/credit_line/client/{contact_id}'
    '/product/{product_id}': CreditLineView(),

    '/api/credit_line/{credit_line}': {
        'view': CreditLineView(),
        'suffix': 'line'
    },

    '/api/credit_line/{credit_line}'
    '/client/{contact_id}': CreditLineView(),

    # Product
    '/api/product/{productId}/'
    'contact_calculate': ApplicationPaymentPlanView(),

    # Companie
    '/api/companies/{companie_uuid}/'
    'disbursements': CompaniesDisbuersementsView(),

    '/api/companies/{companie_uuid}/'
    'disbursements/states/{flow_state}': CompaniesDisbuersementsByStateView()
}
