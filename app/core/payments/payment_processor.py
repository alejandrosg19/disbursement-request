from config import settings


class StorePayment():

    def amortization_calculate(self,
                               to_pay_for_line: dict,
                               amount_paid: int) -> dict:
        """[summary]
        Args:
            to_pay_for_line (dict): 
                {
                "1222": {
                    "date": "2020-08-18", # not required
                    "total": 40,
                    "value": 30,
                    "last_quota": 50
                },
                "2222": {
                    "date": "2020-08-18",  # not required
                    "total": 20,
                    "value": 10,
                    "last_quota": 30
                }
                }
            amount_paid (int): 100

        Returns:
            dict: 
                {
                "remain": 40,
                    "amount_by_app": {
                        "1222": 40,
                        "2222": 20
                    }
                }
        """

        amount_remain = amount_paid
        order_of_amortization = settings.ORDER_OF_AMORTIZATION
        amort_pos = 0
        amount_by_app = {}
        should_process = True

        while should_process == True:
            for app_uid, to_pay in to_pay_for_line.items():
                amount_remain += amount_by_app[app_uid] if amort_pos > 0 else 0

                amortization_key = order_of_amortization[amort_pos]
                item_to_pay_amount = to_pay[
                    amortization_key] if amortization_key in to_pay else 0

                is_amount_left = amount_remain - item_to_pay_amount
                if is_amount_left > 0:
                    amount_by_app[app_uid] = item_to_pay_amount
                    amount_remain = is_amount_left
                else:
                    amount_by_app[app_uid] = amount_remain
                    amount_remain = 0

            should_process = False if amort_pos == len(
                order_of_amortization) - 1 or amount_remain == 0 else True
            amort_pos += 1

        # To avoid the creation of payments with zero values
        list_keys = [key for key, value in amount_by_app.items() if value == 0]
        if list_keys:
            map(amount_by_app.pop, list_keys)

        return {
            "remain": round(amount_remain, 2),
            "amount_by_app": amount_by_app
        }
