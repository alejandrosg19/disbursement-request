from .views import HealthViews
from .views import ApplicationView
from .views import ApplicationPaymentPlanView
from .views import ApplicationTransitionView
from .views import CreditLineView

from config import api
from config import app

app.add_route(
    '/api/credit_line/client/{contactId}/product/{productId}',
    CreditLineView()
)

app.add_route(
    '/api/product/{productId}/contact_calculate',
    ApplicationPaymentPlanView()
)

app.add_route(
    '/api/contacts/{contactId}/product/{productId}/application',
    ApplicationView()
)

app.add_route(
    '/api/contacts/{contactId}/applications/'
    '{disbursedId}/change-state/{state}',
    ApplicationTransitionView()
)

app.add_route(
    '/health',
    HealthViews()
)

api.register(app)
