import uuid
from config import redis
from config.settings import REDIS_OTP_KEY
from .task import validate_and_save_otp, store_products
from app.core.common.helpers import get_base_records
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    DisbursementQuerySet,
    ProductsQuerySet,
    CreditLinesModel,
    ExternalProductsQuerySet
)
from app.core.common.infraestructure.utils import (
    credit_line_utils
)
from app.core.common.exceptions import (
    InvalidOtpDatalength,
    DataOtpNotFound,
    CreditLineBlocked,
    CreditLineNotFound,
    OtpTypeNotFound,
    IncorrectAmount,
    CreditLineNotActive,
    BlockingState,
    InsufficientFunds,
    NotDisbursementWithCodeOTP,
    DisbursementNotFound,
    ProductsReturnNotFound
)
from app.core.common.enums import (
    OtpTypes,
    DisbursementStatus,
    WaldosStatusResponse,
    WaldosStatusCodeResponse
)
from app.core.common.utils import (
    get_now,
    parse_date,
    add_or_substract_time,
    str_date
)
from app.core.disbursement_request.transition_process import TransitionProcess


class OtpProcess:

    @staticmethod
    def store_otp(data: object) -> object:
        """[summary]

        Args:
            data (object): {
                "code_str": "line_credit_str"
            }
        Returns: 200
        """
        if len(data) > 1 or not data:
            raise InvalidOtpDatalength(len(data))

        for code_otp, otp_info in data.items():
            continue

        validate_and_save_otp.delay(code_otp, otp_info)

        return {
            "message": "code otp will be validated"
        }

    @staticmethod
    def store_transaction(info_transaction: object) -> object:
        """[summary]
        Args:
            info_transaction (object): {
                "code": "string",
                "pos_transaction_id": "string",
                "store": "string",
                "date": "date|yyyy-mm-dd hh:mm:ss",
                "caja": "string",
                "cajero": "string",
                "importe": "string",
                "products": {
                "product_name": {
                    "quantity": "int",
                    "unit_value": "int",
                    "total_value": "int",
                    "reference": "string"
                }
                }
            }
        """
        otp_code = info_transaction.get("code", None)
        redis_otp_key = "{}{}".format(
            REDIS_OTP_KEY,
            otp_code
        )
        info_otp = redis.get(redis_otp_key)

        if not info_otp:
            raise DataOtpNotFound(redis_otp_key)

        data_otp = eval(info_otp)
        type_transaction = data_otp.get("type", None)

        if type_transaction != OtpTypes.CREDIT.value:
            raise OtpTypeNotFound

        credit = data_otp.get("reference", None)

        credit_line = CreditLinesQuerySet \
            .get_by_line({'uid': credit, 'deleted_at': None})

        if not credit_line:
            raise CreditLineNotFound

        amount = int(info_transaction.get("importe", 0))
        _ = OtpProcess.validate_rules_credit(
            credit_line,
            amount
        )
        credit_configuration = CreditRequestQuerySet \
            .get_credit_configuration(credit_line)

        contact_id, product_id = (
            credit_line.contact_id, credit_line.product_id)

        params = {
            "contactId": contact_id,
            "productId": product_id
        }

        balance = DisbursementHandler.take_amount_from_enabled(credit_line,
                                                               amount)

        contact, product, _ = get_base_records(params)
        data = {
            "amount": amount,
            "otp_code": otp_code
        }
        disbursement = OtpProcess.create_disbursement(
            data,
            credit_configuration,
            contact,
            product,
            credit_line
        )

        params = {
            "state": DisbursementStatus.DISBURSED.value
        }
        data = {
            "reason": "Waldos",
            "startDate": get_now(True)
        }

        product_transitions = ProductsQuerySet.get_transitions_config(product)
        transition_processor = TransitionProcess(
            data=data,
            params=params,
            disbursement=disbursement,
            transitions=product_transitions,
            product=product
        )
        transition_processor.run()

        products = info_transaction.get("products", {})
        store_products.delay(
            products,
            str(disbursement["uuid"])
        )

        redis.delete(redis_otp_key)

        return {
            "customer_name": contact.get("name"),
            "credit_line": credit_line.uid,
            "purchase_id": disbursement.get("uuid"),
            "balance": balance,
            "status": WaldosStatusResponse.APPROVED.value,
            "status_code": WaldosStatusCodeResponse.APPROVED.value,
            "created_at": get_now()
        }

    @staticmethod
    def validate_rules_credit(credit_line, amount):
        if not credit_line_utils.valid_is_active(credit_line):
            raise CreditLineNotActive
        if not credit_line_utils.valid_state(credit_line):
            raise BlockingState(credit_line.state)
        if credit_line_utils.valid_is_blocked(credit_line):
            raise CreditLineBlocked
        if amount <= 0:
            raise IncorrectAmount(amount)

        amount_enabled = int(credit_line.amount_allowed)
        remaining_funds = amount_enabled - amount

        if remaining_funds < 0:
            raise InsufficientFunds

        return remaining_funds

    @staticmethod
    def create_disbursement(
            data,
            credit_configuration,
            contact,
            product,
            credit_line):

        disbursement_data = {
            'uuid': str(uuid.uuid4()),
            'contact_id': str(contact['id']),
            'product_id': str(product['uuid']),
            'credit_line_id': str(credit_line.id),
            'policies': "we need that products api give us this key",
            'flow_state': DisbursementStatus.INIT.value,
            'flow_state_reason': "disbursement request creation",
            'request_date': get_now(),
            'plan_start_date': get_now(),
            'plan_finish_date': None,
            'quotas': [],
            'calculator_config': {
                'constants': credit_configuration['constants'],
                'period': credit_configuration['period'],
                'output': credit_configuration['output'],
            },
            'contact_bank': {},
            'contact_forms': {},
            'principal': data.get('amount'),
            'original_principal': data.get('amount'),
            'periods': 1,  # TODO validate
            'period_type': credit_configuration['period'].get('type', ''),
            'days_late': 0,
            'is_active': 'true',
            'concept': "Waldos",  # TODO,
            'otp_code': data.get("otp_code"),
            'created_at': get_now(),
            'updated_at': get_now(),
            'deleted_at': None,
            'closed_at': None
        }
        return DisbursementQuerySet.save_record(disbursement_data)

    @staticmethod
    def reverse_of_purchase(data: dict) -> dict:

        # disbursements created in the last 10 min______
        date_filter = str_date(add_or_substract_time(
            parse_date(get_now()),
            {"minutes": 10}))

        # Update disbursement and release capitan of line
        filter_disbursement = {
            'otp_code': data.get('code', None),
            'created_at__gte': date_filter
        }
        order_by = '-created_at'

        disbursement = DisbursementQuerySet.find_order(
            filter_disbursement,
            order_by)

        if not disbursement:
            raise NotDisbursementWithCodeOTP

        disbursement = disbursement[0]

        params = {
            'contactId': disbursement.contact_id,
            'disbursedId': disbursement.uuid,
            'state': 'reversed'
        }
        data_to_send = {
            'startDate': get_now()
        }

        DisbursementHandler.change_state(params, data_to_send)

        # information to return______________________________
        contact, _, _ = get_base_records(
            {'contactId': disbursement.contact_id})

        credit_line = CreditLinesModel.find(
            {'id': disbursement.credit_line_id})

        response = {
            'customer_name': contact['name'],
            'credit_line': credit_line.uuid,
            'purchase_id': disbursement.uuid,
            'balance': credit_line.balance,
            "status": WaldosStatusResponse.APPROVED.value,
            "status_code": WaldosStatusCodeResponse.APPROVED.value,
            'created_at': get_now()
        }

        return response

    @staticmethod
    def items_return(data: object) -> dict:
        """[summary]
        Args:
            data (object): {
                "purchase_id": "string",
                "products": {
                    "product_name": {
                        "quantity": "int",
                        "reference": "string"
                    }
                }
            }

        Returns:
            dict: {
                "credit_line": "string",
                "purchase_id": "string",
                "balance": "string",
                "status": "approved",
                "status_code": "01",
                "created_at": "date|yyyy-mm-dd hh:mm:ss"
            }
        """
        purchase_id = data.get("purchase_id", None)
        query_disbursement = {
            "uuid": purchase_id
        }
        disbursement = DisbursementQuerySet.find(query_disbursement)
        query_credit_line = {
            'id': disbursement.credit_line_id
        }
        if not disbursement:
            raise DisbursementNotFound

        products = data.get("products", {})
        if not products:
            raise ProductsReturnNotFound

        total_return = 0
        for _, data_product in products.items():

            query_product = {
                "disbursement_uuid": purchase_id,
                "reference": data_product.get("reference", None),
                "returned": 0
            }
            info_product_saved = ExternalProductsQuerySet.find(query_product)

            if info_product_saved:
                orignal_quantity = int(
                    getattr(info_product_saved, "quantity", 0))

                quantity = int(data_product.get("quantity", 0))

                data_to_update = {
                    "updated_at": get_now()
                }

                if not quantity or (quantity >= orignal_quantity):
                    data_to_update["returned"] = 1
                    total_return += int(info_product_saved["total_value"])

                else:
                    data_to_update["quantity"] = orignal_quantity - quantity

                    total_return += (quantity * int(info_product_saved[
                        "unit_value"]))

                ExternalProductsQuerySet.update(
                    query_product,
                    data_to_update
                )
                # TODO update credit line ?

        if total_return:
            data_to_update_disbursement = {
                "principal": int(disbursement["principal"]) - total_return
            }
            DisbursementQuerySet.update(
                query_disbursement,
                data_to_update_disbursement
            )

        credit_line = CreditLinesModel.find(query_credit_line)

        return {
            "credit_line": credit_line.uid,
            "purchase_id": purchase_id,
            "balance": credit_line.balance,  # TODO validete
            "status": WaldosStatusResponse.APPROVED.value,
            "status_code": WaldosStatusCodeResponse.APPROVED.value,
            "created_at": str(disbursement.updated_at)
        }
