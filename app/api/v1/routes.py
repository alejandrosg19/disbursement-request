from .views import CreditRequestView, ProductView, TaskView
from .views import HealthViews
from .views import DisbursementView
from .views import ApplicationPaymentPlanView
from .views import ApplicationTransitionView
from .views import CreditLineView
from .views import DisbursementPaymentView
from .views import DisbursementAmountToPayView
from .views import DisbursementBankInfoView
from .views import DisbursementPrepaidView
from .views import CompaniesDisbuersementsView
from .views import CompaniesDisbuersementsByStateView
from .views import FindOrCreateContactView
from .views import PaymentsView
from .views import ExternalIntegrationView
from .views import CommandsView
from .views import TemplateView


routes = {
    # health
    '/health': HealthViews(),
    '/': HealthViews(),

    # Commands
    '/api/v1/migrate_products': CommandsView(),

    '/api/v1/migrate_credit_request': {
        'view': CommandsView(),
        'suffix': 'migrate_credit_request'
    },

    # Commands
    '/api/v1/test_task': TaskView(),
    '/api/v1/test_calculadora': {
        'view': TaskView(),
        'suffix': 'calculator'
    },
    '/api/v1/test_reporter': {
        'view': TaskView(),
        'suffix': 'send_reporter'
    },
    '/api/v1/release': {
        'view': TaskView(),
        'suffix': 'release_capital'
    },
    '/api/v1/run_action': {
        'view': TaskView(),
        'suffix': 'run_action'
    },
    '/api/v1/manual_update_disbursement': {
        'view': TaskView(),
        'suffix': 'manual_update_disbursement'
    },
    '/api/v1/run_automatic_transitions': {
        'view': TaskView(),
        'suffix': 'run_automatic_transitions'
    },
    '/api/v1/redis/{redis_key}': {
        'view': TaskView(),
        'suffix': 'get_redis'
    },
    '/api/v1/delete_redis/credit_line_id/{credit_line_id}': {
        'view': TaskView(),
        'suffix': 'remove_redis_key'
    },
    '/api/v1/logs': {
        'view': TaskView(),
        'suffix': 'logs'
    },
    '/api/v1/meta': {
        'view': TaskView(),
        'suffix': 'meta'
    },
    '/api/v1/purge_redis': {
        'view': TaskView(),
        'suffix': 'purge'
    },
    '/api/v1/delete_contact/{contact_id}': {
        'view': CreditLineView(),
        'suffix': 'credit_line_payments_and_disbursements'
    },
    # Disbursements
    '/api/v1/disbursements': {
        'view': DisbursementView(),
        'suffix': 'all'
    },
    '/api/v1/disbursement_detail/{app}/{date}': {
        'view': DisbursementView(),
        'suffix': 'disbursement_detail'
    },
    '/api/v1/change-state-credit/{credit_line}/{new_state}': {
        'view': ApplicationTransitionView(),
        'suffix': 'change_state_line'
    },

    '/api/contacts/{contact_id}/disbursement'
    '/{disbursement_id}/change-state/{state}': ApplicationTransitionView(),

    '/api/contacts/{contact_id}/product/{product_id}/'
    'disbursement': DisbursementView(),

    '/api/contacts/{contact_id}/product/{product_id}/'
    'disbursement/is_active': {
        'view': DisbursementView(),
        'suffix': 'is_active'
    },

    '/api/contacts/{contact_id}/product/{product_id}/'
    'disbursement/is_open': {
        'view': DisbursementView(),
        'suffix': 'is_open'
    },

    '/api/contacts/{contact_id}/disbursement/{disbursement_id}'
    '/forms': {
        'view': DisbursementView(),
        'suffix': 'forms'
    },

    '/api/contacts/{contact_id}/disbursement/{disbursement_id}'
    '/disbursement-proof': {
        'view': DisbursementView(),
        'suffix': 'proof'
    },

    '/api/contacts/{contact_id}/disbursements/'
    'payments': DisbursementPaymentView(),

    '/api/contacts/{contact_id}/disbursement/{disbursement_id}/'
    'amount-to-pay': DisbursementAmountToPayView(),

    '/api/contacts/{contact_id}/disbursement/{disbursement_id}/'
    'bank-info': DisbursementBankInfoView(),

    '/api/v1/update_constants/{app_type}/{uid}': {
        'view': DisbursementView(),
        'suffix': 'update_constans'
    },

    '/api/contacts/{contact_id}/disbursement/{disbursement_id}/'
    'get-calc-config': {
        'view': DisbursementView(),
        'suffix': 'calculator'
    },
    '/api/v1/repair_disbursements': {
        'view': DisbursementView(),
        'suffix': 'repair'
    },
    '/api/contacts/{contact_id}/disbursement/{disbursement_id}/'
    'prepaid': DisbursementPrepaidView(),

    '/api/v1/disbursement/{disbursment_uid}/{date}': {
        'view': DisbursementView(),
        'suffix': 'calculator_detail'
    },
    # Contacts
    '/api/contacts/find_or_create': FindOrCreateContactView(),
    '/api/v1/contacts/get_all_info': {
        'view': FindOrCreateContactView(),
        'suffix': 'all_info',
    },
    # Product
    '/api/v1/product/{uuid_product}': {
        'view': ProductView(),
        'suffix': 'product_transitions'
    },

    # Credit line
    '/api/credit_line/validate/{credit_line}': {
        'view': CreditLineView(),
        'suffix': 'validate_line'
    },

    '/api/credit_line/client/{contact_id}': {
        'view': CreditLineView(),
        'suffix': 'line_by_contact'
    },

    '/api/credit_line/client/{contact_id}'
    '/product/{product_id}/create': {
        'view': CreditLineView(),
        'suffix': 'create'
    },

    '/api/credit_line/create': {
        'view': CreditLineView(),
        'suffix': 'create_credit_line'
    },

    '/api/credit_line/client/{contact_id}'
    '/product/{product_id}': {
        'view': CreditLineView(),
        'suffix': 'by_client_product'
    },

    '/api/credit_line/{credit_line}': {
        'view': CreditLineView(),
        'suffix': 'line'
    },

    '/api/update_credit_line/{credit_line_uid}': {
        'view': CreditLineView(),
        'suffix': 'credit_line_on_demand'
    },

    '/api/credit_line/{credit_line}'

    '/client/{contact_id}': CreditLineView(),
    '/api/v1/credit_lines': {
        'view': CreditLineView(),
        'suffix': 'credit_lines'
    },
    '/api/v1/update_request': {
        'view': CreditLineView(),
        'suffix': 'update_request'
    },
    '/api/v1/update_request/update/{update_request_uid}': {
        'view': CreditLineView(),
        'suffix': 'update_request_put'
    },

    '/api/v1/update_request/apply/{update_request_uid}': {
        'view': CreditLineView(),
        'suffix': 'update_request_apply'
    },
    '/api/v1/applications_constants/type/{app_type}': {
        'view': CreditLineView(),
        'suffix': 'applications_constants'
    },
    '/api/v1/all_applications_constants/{product_uuid}': {
        'view': CreditLineView(),
        'suffix': 'all_applications_constants'
    },
    # Product
    '/api/contacts/{contact_id}/product/{product_id}/'
    'contact_calculate': ApplicationPaymentPlanView(),

    '/api/payment_plan/credit_line/{credit_line_uid}': {
        'view': ApplicationPaymentPlanView(),
        'suffix': "payment_plan_by_credit_line",
    },

    '/api/payment_plan/credit_request/{code}': {
        'view': ApplicationPaymentPlanView(),
        'suffix': "payment_plan_by_credit_request",
    },

    # Companie
    '/api/companies/{companie_uuid}/'
    'disbursements': CompaniesDisbuersementsView(),

    '/api/companies/{companie_uuid}/'
    'disbursements/states/{flow_state}': CompaniesDisbuersementsByStateView(),

    # payment methods
    '/api/payments/methods': PaymentsView(),

    # payments
    '/api/payments_request': {
        'view': PaymentsView(),
        'suffix': 'payments_request'
    },
    '/api/payments/{pay_id}': {
        'view': PaymentsView(),
        'suffix': 'update_payment'
    },
    '/api/delete_payments_request': {
        'view': PaymentsView(),
        'suffix': 'delete_payments_request'
    },
    '/api/delete_payments': {
        'view': PaymentsView(),
        'suffix': 'delete_payments'
    },
    '/api/v1/payment_detail/{payment_reference}/': {
        'view': PaymentsView(),
        'suffix': 'by_payment_reference'
    },

    '/api/v1/re-amortization-payments': {
        'view': PaymentsView(),
        'suffix': 're_amortization_payments'
    },

    '/api/v1/query-payments': {
        'view': PaymentsView(),
        'suffix': 'execute_query'
    },

    # Waldo's
    '/api/v1/otp': {
        'view': ExternalIntegrationView(),
        'suffix': 'otp'
    },
    '/api/v1/transaction': {
        'view': ExternalIntegrationView(),
        'suffix': 'transaction'
    },
    '/api/v1/transaction/reverse': {
        'view': ExternalIntegrationView(),
        'suffix': 'reverse'
    },
    '/api/v1/transaction/item-return': {
        'view': ExternalIntegrationView(),
        'suffix': 'return'
    },
    '/api/v1/reverse/reference/{reverse_reference}/'
    'purchase/{purchase_id}': {
        'view': ExternalIntegrationView(),
        'suffix': 'reverse_item_return'
    },

    # DataLogic and external
    '/api/v1/credit/{credit_line_uid}': {
        'view': ExternalIntegrationView(),
        'suffix': 'information'
    },
    '/api/v1/payment': {
        'view': ExternalIntegrationView(),
        'suffix': 'payment'
    },
    '/api/v1/payment/{reference}/reverse': {
        'view': ExternalIntegrationView(),
        'suffix': 'payment_reverse'
    },

    # Transactions
    '/api/v1/transactions': {
        'view': DisbursementPaymentView(),
        'suffix': 'transactions'
    },

    # Credit Request
    '/api/v1/credit_request': CreditRequestView(),
    '/api/v1/credit_request/update_request/{code}': CreditRequestView(),
    '/api/v1/get_update_request': {
        'view': CreditRequestView(),
        'suffix': 'update_request'
    },
    '/api/v1/update_request/accept_denny/{uid}': {
        'view': CreditRequestView(),
        'suffix': 'accept_denny_update_request'
    },
    # Templates
    '/api/v1/template/{name_template}': TemplateView()
}
