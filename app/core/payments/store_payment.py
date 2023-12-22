import uuid
import json
from typing import Union
from bson import ObjectId
from config import logger
from constants_and_utils.utils.helpers import recursive_get
from sqlalchemy import desc

from config import settings, Session, redis
from .handling_exceptions import handle_exceptions_payments

from app.core.common.utils import get_now
from app.core.common.models.mysql import (
    Payments,
    PaymentRequest,
    PaymentReturns
)
from app.core.common.exceptions import (
    PaymentRequestNotFound,
    DisbursementIdInvalid,
    ErrorPaymentRequestCalculate
)
from app.core.common.helpers import get_base_records
from app.core.common.calculate_process import (
    CalculateProcess
)
from app.core.common.enums import DisbursementStatus, VersionsCalculator
from app.core.common.infraestructure.queryset import (
    PaymentMethodsSqlQuerySet,
    ProductsQuerySet,
    PaymentsQuerySet,
    PaymentRequestSqlQuerySet,
    DisbursementQuerySet
)
from app.core.common.transaction_notifications import (
    NotifyTransaction
)


class StorePayment:

    def run(self, payment_request_id: str) -> Union[str, bool]:
        """[summary]

        Args:
            payment_request_id (str): [payment_request_id to process]

        Raises:
            PaymentRequestNotFound: [Payment request not found]
            DisbursementNotFound: [Disbursements not found]

        Returns:
            str: [payment_request_id processed]
        """

        # 1* Default values ---------------------------------------------------
        self.payment_request_id = payment_request_id
        self.payment_request = None
        self.payment_request_date = None
        self.values_to_pay = []

        self.session = None
        self.make_return = False
        self.error_payment_process = False
        self.error = None
        self.extra = None

        # 2* get payment_request and disbursements  ---------------------------
        self.find_payment_request()
        if not self.payment_request:
            logger.info("payment_request {} ya fue calulado".format(
                self.payment_request_id))
            raise PaymentRequestNotFound

        self.credit_line_id = self.payment_request.credit_line_id
        self.payment_request_date = str(self.payment_request.date_to_calculate)

        self.key_process = "payment_requests_{}".format(
            self.payment_request.sign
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

        self.get_disbursements()
        if not self.disbursements:
            self.update_payment_request_and_make_return()
            logger.info("No hay desembolsos para el payment request: {} ".format(
                str(self.payment_request_id)))
            return True

        # 3* Calculate amortization and store base payment --------------------
        self.get_values_to_pay(self.disbursements,
                               self.payment_request_date,
                               self.payment_request
                               )

        self.amortization = self.amortization_calculate(
            self.values_to_pay,
            float(self.payment_request.amount)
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
            list_disbursement_processed
        )

        return self.payment_request_id

    @handle_exceptions_payments
    def validate_and_save_disbursements_and_paymets(self, disbursement_processed):
        self.session = Session()

        for disbursement in disbursement_processed:
            self.update_payment(disbursement)

        self.update_payment_request(self.amortization)

        if self.make_return:
            payment_return = self.make_return_if_exists(
                self.amortization["remain"]
            )
            self.session.add(payment_return)
            if self.error_payment_process:
                self.delete_payments()

        self.session.commit()

    def find_payment_request(self):
        self.payment_request_query = {
            "id": self.payment_request_id,
            "is_calculated": 0
        }
        self.payment_request = PaymentRequestSqlQuerySet.find(
            self.payment_request_query, True)

    def get_disbursements(self):
        """[Get get_disbursements by disbursement_id or credit_line]
        """
        filter_date = '{} {}'.format(self.payment_request_date, "23:59:59")

        query_disbursements = {
            "credit_line_id": str(self.payment_request.credit_line_id),
            "deleted_at": None,
            "plan_start_date__lte": filter_date,
            "flow_state__in": [
                DisbursementStatus.DISBURSED.value
            ]
        }

        if self.payment_request.disbursement_id and str(
                self.payment_request.disbursement_id) != "None":

            if not ObjectId.is_valid(self.payment_request.disbursement_id):
                raise DisbursementIdInvalid

            query_disbursements["id"] = self.payment_request.disbursement_id

        self.disbursements = DisbursementQuerySet.find_all(query_disbursements)
        if not self.disbursements:
            logger.info("no disbursements for: {}".format(
                query_disbursements))

    def get_values_to_pay(self,
                          disbursements: list,
                          payment_date: str,  # NOSONAR
                          payment_request: object) -> list:  # NOSONAR
        """[summary]

        Args:
            disbursements (list)
            self.payment_request_date (str): [2020-08-18]
            payment_request (object)

        Returns:
            list:
                [
                    {
                        "value": 70000,
                        "total": 150000,
                        "date": "2020-08-18",
                        "last_quota": 30000,
                        "uid": _id_mongo,
                    },
                {
                    "value": 250000,
                    "total": 200000,
                    "date": "2020-08-18",
                    "last_quota": 100000,
                    "uid": _id_mongo,
                }
            ]
        """
        for disbursement in disbursements:
            info_cal = self.get_info_from_calculator(
                disbursement,
                self.payment_request_date
            )
            value_to_pay = recursive_get(info_cal.result,
                                         'data.total.0.daypay',
                                         default={},
                                         )

            if value_to_pay:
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

    def create_or_update_base_payment(self, disbursement, single_amortization):
        session_payment = Session()

        query_payment = {
            "payment_request_id": self.payment_request.id,
            "disbursement_id": str(disbursement.id),
            "date_at": self.payment_request.date_to_calculate,
            "capital": 0,
            "total_charges": 0,
            "deleted_at": None
        }

        record = session_payment.query(Payments).filter_by(**query_payment)
        data_to_save = {
            "uuid": str(uuid.uuid4()),
            "payment_request_id": self.payment_request.id,
            "disbursement_id": str(disbursement.id),
            "date_at": self.payment_request.date_to_calculate,
            "original_amount": single_amortization,
            "created_at": get_now(),
            "applied_amount": single_amortization,
            "meta_charges": '',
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

    def update_payment(self, disbursement):

        calculator_info_obj = self.get_info_from_calculator(
            disbursement,
            self.payment_request_date
        )

        query_payment = {
            "payment_request_id": self.payment_request.id,
            "disbursement_id": str(disbursement.id),
            "deleted_at": None
        }

        # GET last payment from app -------------------------------------------
        payment = self.session.query(Payments).filter_by(
            **query_payment).order_by(desc(Payments.created_at)).first()

        if not payment:
            self.error = "Payment not found"
            self.extra = calculator_info_obj.calculator_object
            raise ValueError

        # GET calculate and compare values ------------------------------------
        charges_detail = calculator_info_obj.payment_cascade(True)
        meta_calculate = calculator_info_obj.get_info_meta_calculate()
        last_paid_to_capital = charges_detail.get("capital_paid", 0)
        # GET capital paid till last full updated payment in db and quotas covered by
        # that last payment
        quotas_and_payments_capital_sum = calculator_info_obj.quotas_capital_and_payments_capital()
        capital_paid_total = quotas_and_payments_capital_sum[
            'capital_paid_till_now'] + last_paid_to_capital
        capital_paid_in_advance = capital_paid_total - \
            quotas_and_payments_capital_sum['covered_quotas_capital']
        debt_left = calculator_info_obj.accumulated(True)
        debt_left['today_to_pay'] = meta_calculate['todayToPay']
        debt_left['capital_paid_in_advance'] = 0 if capital_paid_in_advance <= 0 else capital_paid_in_advance
        payment.debt_left = json.dumps(debt_left)
        charges_detail['chargesTotal'] = charges_detail.get("charges_total", 0)
        charges_detail['lastPaidToCapital'] = last_paid_to_capital
        payment.capital = charges_detail['lastPaidToCapital']

        # The meta calculate here is changed because before it prevented the storage
        # of charges in the payment
        meta_calculate["calculatorObject"] = calculator_info_obj.calculator_object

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
            logger.error(self.error)
            self.error_payment_process = True
        try:
            if not self.error_payment_process:
                NotifyTransaction.notify(payment)
        except Exception as e:
            error = "NotifyTransaction error {}".format(e)
            logger.error(error)

    def update_payment_request(self, algorithm_result):
        payment_request = self.session.query(PaymentRequest).filter_by(
            **self.payment_request_query).first()

        query_payment_request = {
            "id": payment_request.id
        }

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

    def make_return_if_exists(self, amount):
        payment_return = PaymentReturns()

        bank_id = None
        payment_methods = PaymentMethodsSqlQuerySet.find({
            "id": self.payment_request.payment_method_id
        })

        if payment_methods:
            bank_id = payment_methods.get("bank_id", None)

        data_payment_return = {
            "amount": amount,
            "description": settings.DESCRIPTION_PAYMENT_RETURN,
            "incoming_bank_id": bank_id,
            "payment_request_id": self.payment_request_id,
            "created_at": get_now(),
        }
        for key, value in data_payment_return.items():
            setattr(payment_return, key, value)

        return payment_return

    def delete_payments(self):
        query_payment = {
            "payment_request_id": self.payment_request.id
        }
        payments = self.session.query(Payments).filter_by(
            **query_payment).order_by(desc(Payments.created_at)).all()
        for payment in payments:
            payment.deleted_at = get_now()

    def update_payment_request_and_make_return(self):
        """[Update paymentrequest
            and payment return
            if not exists disbursements]
        """
        session = Session()
        # Update Payment return ----------------------------------------------
        payment_return = self.make_return_if_exists(
            self.payment_request.amount
        )
        session.add(payment_return)

        # Update Payment requests ---------------------------------------------
        payment_request = session.query(PaymentRequest).filter_by(
            **self.payment_request_query).first()

        obj_to_update = self.get_object_default_payment_request()

        for key, value in obj_to_update.items():
            setattr(payment_request, key, value)
        session.commit()

    def get_object_default_payment_request(self):
        return {
            "updated_at": get_now(),
            "processed_at": get_now(),
            "is_calculated": True
        }

    @staticmethod
    def amortization_calculate(to_pay_for_line: list,
                               amount_paid: float) -> dict:
        """[summary]
        Args:
            to_pay_for_line (list):
            [
                {
                    "date": "2020-08-18", # not required
                    "total": 40,
                    "value": 30,
                    "last_quota": 50,
                    "uid": 2332
                },
                {
                    "date": "2020-08-18",  # not required
                    "total": 20,
                    "value": 10,
                    "last_quota": 30,
                    "uid": 2332
                }
            ]
            amount_paid (float): 100.0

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
            'calculator_{}'.format(VersionsCalculator.DEFAULT.value))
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
