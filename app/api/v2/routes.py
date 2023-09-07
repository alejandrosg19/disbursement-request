from .views import (
    PaymentPlanView,
    PaymentView
)

routes = {
    '/api/v2/payment_plan/{product_uuid}': PaymentPlanView(),
    # payments
    '/api/v2/payment': PaymentView(),

    '/api/v2/payment/{payment_id}/reverse': {
        'view': PaymentView(),
        'suffix': 'payment_reverse'
    }
}
