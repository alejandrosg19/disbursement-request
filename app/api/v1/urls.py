from .views import HealthViews
from .views import ApplicationCreateView
from .views import ApplicationPaymentPlanView

from config import api
from config import app

app.add_route(
    '/api/contacts/{contactId}/product/{productId}/application',
    ApplicationCreateView()
)

app.add_route(
    '/api/product/{productId}/contact_calculate',
    ApplicationPaymentPlanView()
)

app.add_route(
    '/health',
    HealthViews()
)

api.register(app)