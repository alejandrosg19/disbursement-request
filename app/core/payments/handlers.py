from app.core.common.infraestructure.queryset import PaymentMethodsSqlQuerySet


class PaymentsHandler:
    @staticmethod
    def get_payment_methods():
        payment_methods = PaymentMethodsSqlQuerySet.return_all_data()

        resume_payment_methods = [
            {
                "uuid": pay_method['uuid'],
                "nombre": pay_method['name']
            }
            for pay_method in payment_methods]

        return resume_payment_methods
