import json
import uuid
from sqlalchemy import desc
from mongomock import ObjectId
from concurrent.futures import wait
from concurrent.futures import ThreadPoolExecutor
from config import Session, logger, settings, redis
from app.core.common.helpers import get_base_records
from app.core.common.utils import get_now, meta_date
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.calculate_process import CalculateProcess
from app.core.common.models.mysql import PaymentRequest, Payments
from app.core.payments_v2.handle_error import handle_exceptions_payments
from app.core.common.enums import DisbursementStatus, VersionsCalculator
from app.core.common.exceptions import (
    DisbursementIdInvalid,
    ErrorPaymentRequestCalculate
)
from app.core.payments_v2.exceptions import (
    DisbursementHasNoDebtDate,
    ErrorSendingPayment,
    NotDisbursementsForPaymentRequest
)
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    PaymentRequestSqlQuerySet,
    PaymentsQuerySet,
    ProductsQuerySet
)


class StorePayment:

    def run(self, payment_request: dict) -> list:
        # 1* Default values ---------------------------------------------------
        self.payment_request_id = str(payment_request.get('id'))
        self.payment_request = payment_request
        self.values_to_pay = []

        self.session = None
        self.info_cal = None
        self.make_return = False
        self.error = None
        self.extra = None

        self.payment_request_date = str(payment_request.get('date_to_calculate'))

        self.key_process = "payment_requests_{}".format(
            self.payment_request.get('sign')
        )

        procces_payment_request_id = redis.get(self.key_process)
        if procces_payment_request_id:
            logger.info("{} en redis timeline con info {}".format(
                self.key_process,
                redis.ttl(self.key_process)
            ))
            if redis.ttl(self.key_process) > 910 or redis.ttl(self.key_process) == -1:
                redis.delete(self.key_process)
                logger.info("Eliminado de redis {} ".format(
                    procces_payment_request_id))
            return False

        redis.set(
            self.key_process,
            str(self.payment_request_id),
            ex=86400
        )

        # 2* get disbursements  ----------------------------------------------
        self.get_disbursements()
        if not self.disbursements:
            logger.info("No hay desembolsos para el payment request: {} ".format(
                str(self.payment_request_id)))
            raise NotDisbursementsForPaymentRequest(str(self.payment_request_id))

        # 3* Calculate amortization and store base payment --------------------
        self.get_values_to_pay(self.disbursements)

        self.amortization = self.amortization_calculate(
            self.values_to_pay,
            float(self.payment_request.get('amount'))
        )

        # Info to save in meta_calculator
        self.values_to_pay.append({
            'calculations_remain': self.amortization["remain"]
        })

        # Create or update base payment --------------------------------------
        list_disbursement_processed = []
        for disbursement in self.disbursements:
            single_amortization = self.amortization.get(
                "amount_by_app", {}).get(str(disbursement.id))

            if single_amortization is None:
                # it means there is no payment for the disbursement
                continue

            self.create_or_update_base_payment(
                disbursement,
                single_amortization
            )

            list_disbursement_processed.append(disbursement)

        # 4* Validate and store  ----------------------------------------------
        self.validate_and_save_disbursements_and_paymets(
            list_disbursement_processed)

    def get_disbursements(self) -> None:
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

            query_disbursements["id"] = self.payment_request.get(
                'disbursement_id'
            )

        self.disbursements = DisbursementQuerySet.find_all(query_disbursements)

        if not self.disbursements:
            logger.info("no disbursements for: {}".format(
                query_disbursements))

    def get_values_to_pay(self, disbursements: dict) -> list:
        """_summary_

        Args:
            disbursements (dict): list disbursements

        Returns:
            list:
                [
                    {
                        "payment_date": "2020-08-18",
                        "total_quota": 70000,
                        "total_credit": 150000,
                        "total_late_quota": 30000,
                        "uid": _id_mongo,
                    },
                    {
                        "payment_date": "2020-08-18",
                        "total_quota": 70000,
                        "total_credit": 150000,
                        "total_late_quota": 30000,
                        "uid": _id_mongo,
                    },
            ]
        """
        for disbursement in disbursements:
            self.info_cal = self.get_info_from_calculator(
                disbursement,
                self.payment_request_date
            )

            if not self.info_cal.result.get('data'):
                error_disbursement = "The disbursement {} to date {} does not have any debt".format(
                    disbursement.uid,
                    self.payment_request_date
                )
                logger.info(error_disbursement)
                raise DisbursementHasNoDebtDate(disbursement.uid,
                                                self.payment_request_date)

            value_to_pay = recursive_get(self.info_cal.result,
                                         'data.charges_resume',
                                         default={},
                                         )
            if value_to_pay:
                del value_to_pay['items']
                value_to_pay["uid"] = str(disbursement.id)

                self.values_to_pay.append(
                    value_to_pay
                )

        if len(disbursements) != len(self.values_to_pay):
            raise ErrorPaymentRequestCalculate(self.payment_request_id)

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

        """_summary_
        Args:
            to_pay_for_line (list):
                [
                    {
                        "payment_date": "2020-08-18",
                        "total_quota": 70000,
                        "total_credit": 150000,
                        "last_quota": 30000,
                        "uid": _id_mongo,
                    },
                    {
                        "payment_date": "2020-08-18",
                        "total_quota": 70000,
                        "total_credit": 150000,
                        "last_quota": 30000,
                        "uid": _id_mongo,
                    },
            ]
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
        order_of_amortization = settings.ORDER_OF_AMORTIZATION.get(
            'calculator_{}'.format(VersionsCalculator.MOVISTAR.value))
        amort_pos = 0
        amount_by_app = {}
        should_process = True

        while should_process:
            for to_pay in to_pay_for_line:
                app_uid = to_pay["uid"]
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
        amount_by_app_copy = amount_by_app.copy()
        [amount_by_app.pop(key)
         for key, value in amount_by_app_copy.items() if value == 0]
        # To release memory
        amount_by_app_copy = None

        return {
            "remain": round(amount_remain, 2),
            "amount_by_app": amount_by_app
        }

    def create_or_update_base_payment(self,
                                      disbursement: object,
                                      single_amortization: dict) -> object:
        """_summary_

        Args:
            disbursement: object disbursement
            single_amortization: dict

        Returns:
            object payment update
        """
        session_payment = Session()

        query_payment = {
            "payment_request_id": self.payment_request_id,
            "disbursement_id": str(disbursement.id),
            "date_at": self.payment_request.get('date_to_calculate'),
            "capital": 0,
            "total_charges": 0,
            "deleted_at": None
        }

        record = session_payment.query(Payments).filter_by(**query_payment)
        data_to_save = {
            "uuid": str(uuid.uuid4()),
            "payment_request_id": self.payment_request_id,
            "disbursement_id": str(disbursement.id),
            "date_at": self.payment_request.get('date_to_calculate'),
            "original_amount": single_amortization,
            "created_at": get_now(),
            "applied_amount": single_amortization,
            "meta_charges": '/tmp',
            "capital": 0,
            "total_charges": 0
        }
        # Update or create
        payment = Payments()
        if record.count():
            payment = record.first()

        for key, value in data_to_save.items():
            setattr(payment, key, value)

        session_payment.add(payment)
        session_payment.commit()

        return payment

    @handle_exceptions_payments
    def validate_and_save_disbursements_and_paymets(self,
                                                    disbursement_list: list,
                                                    ) -> None:
        """_summary_

        Args:
            disbursement_processed: list of disbursements processed
            list_payments_to_send: list of payments to send

        Returns:
            None
        """
        self.session = Session()

        with ThreadPoolExecutor(
             max_workers=settings.NUMBER_THREADS_FOR_MULTITASKING) as executor:

            futures = []
            for disbursement in disbursement_list:
                future = executor.submit(
                    self.process_send_and_update_payment,
                    disbursement
                )
                futures.append(future)
            wait(futures)

            for future in futures:
                try:
                    future.result()
                except Exception as e:
                    error = "Error send and update payment in Store Payment, msg error: {}".format(
                        e
                    )
                    logger.error(error)
                    raise

        self.update_payment_request(self.amortization)

        if self.make_return:
            payment_return = self.make_return_if_exists(
                self.amortization["remain"]
            )
            self.session.add(payment_return)

        self.session.commit()

    def process_send_and_update_payment(self, disbursement):
        object_calculator = self.send_payment(disbursement)
        self.update_payment(disbursement, object_calculator)

    def send_payment(self, disbursement: object) -> None:
        """_summary_

        Args:
            list_payments_to_send: list of payments to send to calculator

        Raises:
            ErrorSendingPayment: Error sending payment to calculator
        """
        data_payment = {}
        payment = self.find_payment(str(disbursement.id))

        object_calculator = self.get_info_from_calculator(disbursement, "")

        # TODO review key 'calculator', validate opción 1 or 2 depends on what?
        data_payment = {
            "calculator": "movistar",
            "app_uid": disbursement.uid,
            "date": meta_date(payment.date_at, True),
            "amount": str(round(payment.applied_amount, 2)),
            "reference": payment.id,
            "amortization_type": settings.AMORTIATION_TYPE.get(
                                'calculator_movistar')[1]
        }

        response, code = object_calculator.send_payments(data_payment)

        if code != 200:
            raise ErrorSendingPayment(json.loads(response)['message'])

        return object_calculator

    def update_payment(self, disbursement: object, calculator_info_obj: object) -> object:

        """_summary_

        Args:
            disbursement_id: disbursement id

        Returns:
            payment update
        """
        session, payment = self.find_payment(str(disbursement.id), True)

        if not payment:
            self.error = "Payment not found"
            self.extra = calculator_info_obj.calculator_object
            raise ValueError

        meta_calculate = {}

        # GET calculate and compare values ------------------------------------
        charges_detail = calculator_info_obj.payment_cascade(True)
        # save the calculator answer here, because in get_info_meta_calculate
        # recalculate the debt ______________________________________________
        response_calculator = calculator_info_obj.result
        # meta_calculate = calculator_info_obj.get_info_meta_calculate()
        last_paid_to_capital = charges_detail.get("capital_paid", 0)

        # GET capital paid till last full updated payment in db and quotas
        # covered by that last payment____________________________________
        quotas_and_payments_capital_sum = calculator_info_obj.quotas_capital_and_payments_capital()
        capital_paid_total = quotas_and_payments_capital_sum[
            'capital_paid_till_now'] + last_paid_to_capital
        capital_paid_in_advance = capital_paid_total - \
            quotas_and_payments_capital_sum['covered_quotas_capital']
        debt_left = calculator_info_obj.accumulated(True)
        # debt_left['today_to_pay'] = meta_calculate['todayToPay']
        debt_left['capital_paid_in_advance'] = 0 if capital_paid_in_advance <= 0 else capital_paid_in_advance
        payment.debt_left = json.dumps(debt_left)
        charges_detail['chargesTotal'] = charges_detail.get("charges_total", 0)
        charges_detail['lastPaidToCapital'] = last_paid_to_capital

        payment.capital = charges_detail['lastPaidToCapital']

        # Store answer calculator in meta_calculate____________________________
        meta_calculate["responseCalculator"] = response_calculator

        # Store in AWS --------------------------------------------------------
        query_payment = {
            "id": payment.id
        }

        PaymentsQuerySet.save_meta(
            query_payment,
            'meta_calculate',
            meta_calculate
        )

        PaymentsQuerySet.save_meta(
            query_payment,
            'meta_charges',
            charges_detail['charges_detail']
        )

        payment.total_charges = charges_detail['chargesTotal']
        payment.applied_amount = charges_detail[
            'chargesTotal'] + charges_detail['lastPaidToCapital']

        payment.updated_at = get_now(True)

        margin_to_pay = recursive_get(
            settings.TOLERANCE_VALUES,
            "APPLICATION_TOLERANCE_VALUE",
            default=1
        )

        if payment.applied_amount > (payment.original_amount + margin_to_pay):
            self.error = f"""Amount applied greater than the original
            disbursement_id: {str(disbursement.id)}, payment applied:
            {payment.applied_amount}, original payment: {payment.original_amount}"""
            raise ValueError

        session.commit()
        return payment

    def find_payment(self,
                     disbursement_id: str,
                     return_session: bool = False) -> object:

        session = Session()

        query_payment = {
            "payment_request_id": self.payment_request_id,
            "disbursement_id": str(disbursement_id),
            "deleted_at": None
        }

        # GET last payment from app -------------------------------------------
        payment = session.query(Payments).filter_by(
            **query_payment).order_by(desc(Payments.created_at)).first()

        if return_session:
            return session, payment

        return payment

    def update_payment_request(self, algorithm_result: dict) -> None:
        """_summary_

        Args:
            algorithm_result: dict amortization

        Returns:
            None
        """
        query_payment_request = {
            "id": self.payment_request_id,
            "is_calculated": False
        }

        payment_request = self.session.query(PaymentRequest).filter_by(
            **query_payment_request).first()

        PaymentRequestSqlQuerySet.save_meta(
            query_payment_request,
            'meta_calculator',
            self.values_to_pay,
        )

        amount_applied = sum(
            [value for value in self.amortization["amount_by_app"].values()])

        obj_to_update = self.get_object_default_payment_request()
        obj_to_update["amount_applied"] = amount_applied
        obj_to_update["application_amount"] = str(
            algorithm_result["amount_by_app"]
        )

        for key, value in obj_to_update.items():
            setattr(payment_request, key, value)

        min_value_return = recursive_get(
            settings.TOLERANCE_VALUES,
            'minValueReturn',
            default=1
        )
        if self.amortization["remain"] >= float(min_value_return):
            self.make_return = True

    def get_object_default_payment_request(self) -> dict:
        return {
            "updated_at": get_now(),
            "processed_at": get_now(),
            "is_calculated": True
        }
