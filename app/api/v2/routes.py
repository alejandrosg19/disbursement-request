from .views import PaymentPlanView

routes = {
    '/api/v2/payment_plan/{product_uuid}': PaymentPlanView(),
}
