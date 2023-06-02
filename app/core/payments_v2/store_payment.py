# import redis
from config import logger
from mongomock import ObjectId
from app.core.common.utils import get_now
from app.core.common.helpers import get_base_records
from app.core.common.enums import DisbursementStatus
from app.core.common.exceptions import DisbursementIdInvalid
# from app.core.payments_v2.exceptions import PaymentOtherThanDebt
from app.core.common.calculate_process import CalculateProcess
from app.core.common.infraestructure.queryset import DisbursementQuerySet, ProductsQuerySet


class StorePayment:

    def run(self, payment_request: dict) -> list:

        # 1* Default values ---------------------------------------------------
        self.payment_request = payment_request
        self.payment_request_id = str(payment_request.get('id'))
        self.payment_request_date = str(payment_request.get('date_to_calculate'))

        self.key_process = "payment_requests_{}".format(
            self.payment_request.get('sign')
        )

        # procces_payment_request_id = redis.get(self.key_process)
        # if procces_payment_request_id:
        #     logger.info("{} en redis timeline con info {}".format(
        #         self.key_process,
        #         redis.ttl(self.key_process)
        #     ))
        #     if redis.ttl(self.key_process) > 910 or redis.ttl(self.key_process) == -1:
        #         redis.delete(self.key_process)
        #         logger.info("Eliminado de redis {} ".format(
        #             procces_payment_request_id))
        #     return False

        # redis.set(
        #     self.key_process,
        #     str(self.payment_request_id),
        #     ex=86400
        # )

        # 2* get disbursements  ------------------------------------------------
        self.get_disbursements()
        if not self.disbursements:
            logger.info("No hay desembolsos para el payment request: {} ".format(
                str(self.payment_request_id)))
            return True

        # 3* Calculate amortization and store base payment --------------------
        self.get_values_to_pay(self.disbursements)

        # TODO Eventually higher debt payments are allowed
        # if self.values_to_pay != payment_request.get('amount', 0):
        #     raise PaymentOtherThanDebt

        self.amortization = self.amortization_calculate(
            self.values_to_pay,
            float(self.payment_request.get('amount'))
        )

        # import pdb; pdb.set_trace()

        # Create or update base payment --------------------------------------
        # list_disbursement_processed = []
        # for disbursement in self.disbursements:

        #     single_amortization = self.values_to_pay.get(
        #         "resume_disbursements", {}).get(str(disbursement.id))

        #     if single_amortization is None:
        #         # it means there is no payment for the disbursement
        #         continue

        #     self.create_or_update_base_payment(
        #         disbursement,
        #         single_amortization
        #     )

        #     list_disbursement_processed.append(disbursement)

    def get_disbursements(self):
        """ [Get get_disbursements by disbursement_id or credit_line]
        """
        filter_date = '{} {}'.format(
            self.payment_request_date, get_now().split(' ')[1]
        )

        query_disbursements = {
            "credit_line_id": str(self.payment_request.get('credit_line_id')),
            "deleted_at": None,
            "plan_start_date__lte": filter_date,
            "flow_state__in": [
                DisbursementStatus.DISBURSED.value
            ]
        }

        if self.payment_request.get('disbursement_id') and str(
                self.payment_request.get('disbursement_id')) != "None":

            if not ObjectId.is_valid(self.payment_request.get('disbursement_id')):
                raise DisbursementIdInvalid

            query_disbursements["id"] = self.payment_request.get('disbursement_id')

        self.disbursements = DisbursementQuerySet.find_all(query_disbursements)

        if not self.disbursements:
            logger.info("no disbursements for: {}".format(
                query_disbursements))

    def get_values_to_pay(self, disbursements: dict) -> list:
        """_summary_

        Args:
            disbursements (dict): list disbursements

        Returns:
            list: values_to_pay = {
                {
                "resume_disbursements":[
                    {
                        "disbursement": 11111,
                        "resume":{},
                        "total_quota": 11111,
                        "total_credit":0
                        }
                    }
                ],
                "total_debt":111111
                }
            }
        """
        info_cal = None
        total_debt = 0
        self.values_to_pay = {
            'resume_disbursements': [],
            'total_debt': total_debt
        }

        for disbursement in disbursements:
            debt_disbursement = {}

            info_cal = self.get_info_from_calculator(
                disbursement,
                self.payment_request_date
            )

            if not info_cal.result.get('data'):
                error_disbursement = "The disbursement {} to date {} does not have any debt".format(
                    disbursement.uid,
                    self.payment_request_date
                )
                logger.info(error_disbursement)
                continue

            resume = info_cal.result.get('data', {}).get('charges_resume', {})
            total = info_cal.result.get('data', {}).get('charges_resume', {}).get('total_quota', {})

            debt_disbursement = {
                'disbursement_uid': str(disbursement.uid),
                'resume': resume
            }
            self.values_to_pay['resume_disbursements'].append(debt_disbursement)
            total_debt += total

        self.values_to_pay['total_debt'] = total_debt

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

    def amortization_calculate(self, to_pay_for_line: list,
                               amount_paid: float) -> dict:

        amount_remain = amount_paid
        amount_by_app = {}

        for to_pay in to_pay_for_line.get('resume_disbursements', []):
            app_uid = to_pay["disbursement_uid"]
            total_quota = to_pay.get('resume', {}).get('total_quota', 0)
            is_amount_left = amount_remain - total_quota

            if is_amount_left > 0:
                amount_by_app[app_uid] = total_quota
                amount_remain = is_amount_left
            else:
                amount_by_app[app_uid] = amount_remain
                amount_remain = 0

        return {
            "remain": round(amount_remain, 2),
            "amount_by_app": amount_by_app
        }
