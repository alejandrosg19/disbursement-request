from app.core.common.calculate_process import CalculateProcess
from app.core.common.helpers import get_base_records
from app.core.common.infraestructure.queryset import ProductsQuerySet


class StorePayment:

    def run(self, payment_request) -> list:
        self.payment_request = payment_request
        self.payment_request_date = str(payment_request.get('date_to_calculate'))

    def get_values_to_pay(self, disbursements: dict) -> list:
        info_cal = None

        for disbursement in disbursements:
            info_cal = self.get_info_from_calculator(
                disbursement,
                self.payment_request_date
            )
            print(info_cal)

            # import pdb; pdb.set_trace()
        #     value_to_pay = recursive_get(info_cal.result,
        #                                  'data.total.0.daypay',
        #                                  default={},
        #                                  )

        #     if value_to_pay:
        #         value_to_pay["uid"] = str(disbursement.id)

        #         self.values_to_pay.append(
        #             value_to_pay
        #         )

        # if len(disbursements) != len(self.values_to_pay):
        #     raise ErrorPaymentRequestCalculate(self.payment_request_id)

    def get_info_from_calculator(self,
                                 disbursement: dict,
                                 _: str
                                 ) -> object:
        """[summary]

        Args:
            disbursement (dict)
            payment_date (str): 2010-02-10

        Returns:
            Object calculator
        """

        params = {
            "contactId": disbursement["contact_id"],
            "productId": disbursement["product_id"],
        }
        contact, product, _ = get_base_records(params)
        calculations_config = ProductsQuerySet.get_calculation_config(
            product)

        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement,
            specific_date=self.payment_request_date
        )
        _ = calculate_instance.process()

        return calculate_instance
