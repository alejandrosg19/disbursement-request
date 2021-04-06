from .views import HealthViews
from .views import DisbursementView
from .views import ApplicationPaymentPlanView
from .views import ApplicationTransitionView
from .views import CreditLineView
from .views import DisbursementPaymentView


routes = {
    # health
    '/health': HealthViews(),

    # Contacts
    '/api/contacts/{contact_id}/applications'
    '/{disbursed_id}/change-state/{state}': ApplicationTransitionView(),

    '/api/contacts/{contact_id}/product/{product_id}/'
    'disbursements': DisbursementView(),

    '/api/contacts/{contact_id}/product/{product_id}/'
    'disbursements/is_active': {
            'view': DisbursementView(),
            'suffix': 'is_active'
        },

    '/api/contacts/{contact_id}/product/{product_id}/'
    'disbursements/is_open': {
            'view': DisbursementView(),
            'suffix': 'is_open'
        },

    '/api/contacts/{contact_id}/disbursements/'
    'payments': DisbursementPaymentView(),

    '/api/contacts/{contact_id}/disbursements/{disbursement_id}/'
    'calc-config': {
        'view': DisbursementView(),
        'suffix': 'update_constans'
        },

    '/api/contacts/{contact_id}/disbursements/{disbursement_id}/'
    'get-calc-config': DisbursementView(),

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
    'contact_calculate': ApplicationPaymentPlanView()

}
