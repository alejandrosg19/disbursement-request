from .views import HealthViews
from .views import ApplicationView
from .views import ApplicationPaymentPlanView
from .views import ApplicationTransitionView
from .views import CreditLineView


routes = {
    # health
    '/health': HealthViews(),

    # Contacts
    '/api/contacts/{contactId}/applications'
    '/{disbursedId}/change-state/{state}': ApplicationTransitionView(),

    '/api/contacts/{contactId}/product/{productId}/'
    'application': ApplicationView(),

    # Credit line
    '/api/credit_line/client/{contact_id}'
    '/product/{product_id}': CreditLineView(),

    # Product
    '/api/product/{productId}/'
    'contact_calculate': ApplicationPaymentPlanView()

}
