from config import redis
from config.settings import REDIS_OTP_KEY
from app.core.common.enums import OtpTypes
from app.core.common.helpers import get_base_records
from app.core.payments.release_capital import ReleaseCapital
from app.core.disbursement_request.helpers import get_capital_paid
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.disbursement_request.components.send_sms.services import (
    Service as notify_sms
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    CreditLinesModel,
    ExternalProductsQuerySet,
    ReverseModelQuerySet,
    PaymentsQuerySet
)

from app.core.common.exceptions import (
    InvalidOtp,
    DataOtpNotFound,
    CreditLineNotFound,
    NotDisbursementWithCodeOTP,
    DisbursementNotFound,
    ProductsReturnNotFound,
    GeneralMissingParameter,
    ExternalProductNotAllowedReturn,
    ExternalProductNotFound,
    ReverseAlreadyApplied,
    ReverseNotFound,
    ReverseNotLast
)
from app.core.common.enums import (
    WaldosStatusResponse,
    WaldosStatusCodeResponse,
    WaldosOtpStatusCodeResponse,
    DisbursementStatus
)
from app.core.common.utils import (
    get_now,
    parse_date,
    add_or_substract_time,
    str_date,
    format_mongo_object
)
from .task import (
    update_otp_code_status,
    validate_and_save_otp,
    store_products,
)


class OtpProcess:

    @staticmethod
    def store_otp(data: object) -> object:
        """[summary]

        Args:
            data (object): {
                "otp_info": "credit line reference"
                "code_otp": "otp code"
            }
        Returns: 200
        """
        ttl = data.pop("ttl", 0)

        if len(data) < 2 or not data:
            raise InvalidOtp

        code_otp = data.get("code_otp", None)
        otp_info = data.get("otp_info", None)

        validate_and_save_otp.delay(code_otp, otp_info, ttl=ttl)

        return {
            "message": "code otp will be validated",
            "status_code": WaldosOtpStatusCodeResponse.VALIDE_CODE.value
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
        redis_otp = redis.get(redis_otp_key)
        credit_line_uid = redis_otp.decode("utf-8") if redis_otp else None

        if not credit_line_uid:
            raise DataOtpNotFound(redis_otp_key)

        credit_line = CreditLinesQuerySet \
            .get_by_line({'uid': credit_line_uid, 'deleted_at': None})

        if not credit_line:
            raise CreditLineNotFound

        amount = float(info_transaction.get("importe", 0))

        data = {
            "amount": amount,
            "otp_code": otp_code,
            "concept": "POS SYSTEM BUY",
            "metaInfo": {
                "post_transaction_id": info_transaction.get(
                    "pos_transaction_id", None),
                "store": info_transaction.get("store", None),
                "caja": info_transaction.get("caja", None),
                "cajero": info_transaction.get("cajero", None),
            }
        }
        disbursement = OtpProcess.create_disbursement(credit_line, data)

        # updating otp code status to used ______________________________
        update_otp_code_status.delay(otp_code, OtpTypes.USED.value)

        for disbursement_uuid, app in disbursement.items():
            disbursement_uid = app.get('uid', None)
            continue

        disbursement = disbursement[disbursement_uuid]

        automatic_transitions = DisbursementHandler.get_transitions(
            credit_line.credit_request_id
        )

        params = {
            'contactId': credit_line.contact_id,
            'disbursedId': disbursement_uuid,
            'state': ''
        }
        data = {
            'startDate': get_now(True),
            "reason": "Waldos"
        }

        for transition in automatic_transitions:
            params['state'] = transition['to']
            DisbursementHandler.change_state(params, data)

        products = info_transaction.get("products", [])
        store_products.delay(
            products,
            disbursement_uuid
        )

        redis.delete(redis_otp_key)

        params = {
            "contactId": credit_line.contact_id
        }

        contact, _, _ = get_base_records(params)

        credit_line = CreditLinesQuerySet \
            .get_by_line({'uid': credit_line_uid, 'deleted_at': None})

        # notifying disbursement creation
        # TODO validate information to send and eplace component call by class
        data_to_send = {
            "customer_name": contact.get("name"),
            "credit_line": credit_line.uid,
            "purchase_id": disbursement_uid,
            "buy": disbursement['principal'],
            "balance": credit_line.amount_enabled,
            "date": get_now()
        }

        notify_sms.run(
            disbursement=disbursement,
            params={
                "data_to_send": data_to_send
            }
        )

        return {
            "customer_name": contact.get("name"),
            "credit_line": credit_line.uid,
            "purchase_id": disbursement_uid,
            "balance": credit_line.amount_enabled,
            "status": WaldosStatusResponse.APPROVED.value,
            "status_code": WaldosStatusCodeResponse.APPROVED.value,
            "created_at": get_now()
        }

    @staticmethod
    def create_disbursement(credit_line: object, data: dict) -> dict:
        """[summary]

        Args:
            credit_line (object): [Object]
            data (dict): {
                "amount" 100000,
                "otp_code": 123
            }
        Returns:
            dict: [disbursement]
        """

        params_create_disbursement = {
            'contactId': credit_line.contact_id,
            'productId': credit_line.product_id
        }
        data_create_disbursement = {
            "principalAmount": data.get("amount"),
            "numberOfPeriods": credit_line.max_quotas_allowed,
            "otp_code": data.get("otp_code", None),
            "startDate": get_now(),
            "concept": data.get("concept", None),
            "metaInfo": data.get("metaInfo", None)
        }

        return DisbursementHandler.create_disbursement(
            params_create_disbursement,
            data_create_disbursement
        )

    @staticmethod
    def reverse_of_purchase(data: dict) -> dict:
        """[summary]

        Args:
            data (dict): {
                "code" 123,
            }
        Returns:
            dict: {
                'customer_name': string,
                'credit_line': string,
                'purchase_id': string,
                'balance': float,
                "status": string,
                "status_code": int,
                'created_at': string
            }
        """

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
            'state': DisbursementStatus.REVERSED.value
        }
        data_to_send = {
            'startDate': get_now()
        }

        DisbursementHandler.change_state(params, data_to_send)

        # reversing products__________________________________
        query_products = {
            "disbursement_uuid": disbursement.uuid,
            "returned": 0
        }
        data_update = {
            "returned": 1,
            "updated_at": get_now()
        }

        ExternalProductsQuerySet.update_all(query_products, data_update)

        # information to return______________________________
        contact, _, _ = get_base_records(
            {'contactId': disbursement.contact_id})

        credit_line = CreditLinesModel.find(
            {'id': disbursement.credit_line_id})

        response = {
            'customer_name': contact['name'],
            'credit_line': credit_line.uuid,
            'purchase_id': disbursement.uuid,
            'balance': credit_line.amount_enabled,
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
            "uid": purchase_id,
            "flow_state__in": [
                DisbursementStatus.DISBURSED.value
            ]
        }
        disbursement = DisbursementQuerySet.find(query_disbursement)
        if not disbursement:
            raise DisbursementNotFound

        query_credit_line = {
            'id': disbursement.credit_line_id
        }
        credit_line = CreditLinesModel.find(query_credit_line)

        products = data.get("products", [])
        if not products:
            raise ProductsReturnNotFound

        reverse_reference = data.get("reverse_reference", {})
        if not reverse_reference:
            raise GeneralMissingParameter("reverse_reference")

        reverse = ReverseModelQuerySet.find({
            "reference": reverse_reference
        })
        if reverse:
            raise ReverseAlreadyApplied(reverse_reference)

        OtpProcess.validate_and_save_info_reverse({
            "products": products,
            "purchase_id": purchase_id,
            "reverse_reference": reverse_reference
        })

        total_return = 0
        for data_product in products:
            query_product = {
                "disbursement_uuid": disbursement.uuid,
                "reference": data_product.get("reference", None),
                "returned": 0
            }
            info_product_saved = ExternalProductsQuerySet.find(query_product)

            if info_product_saved:
                orignal_quantity = float(
                    getattr(info_product_saved, "quantity", 0))

                quantity = int(data_product.get("quantity", 0))

                data_to_update = {
                    "updated_at": get_now()
                }

                if not quantity or (quantity >= orignal_quantity):
                    data_to_update["returned"] = 1
                    total_return += float(info_product_saved["total_value"])
                else:
                    data_to_update["quantity"] = orignal_quantity - quantity

                    total_return += (quantity * float(info_product_saved[
                        "unit_value"]))

                ExternalProductsQuerySet.update(
                    query_product,
                    data_to_update
                )

        if total_return:
            principal = float(disbursement['principal'])
            total_payments = 0

            payments = PaymentsQuerySet.find_all(
                {'disbursement_id': str(disbursement.id)},
                not_order=True)

            total_payments = get_capital_paid(payments)
            return_validation = principal - total_payments - total_return

            data_to_update_disbursement = {
                "principal": principal - total_return,
                "last_reverse_applied": reverse_reference
            }

            if return_validation <= 0 and not payments:
                params = {
                    'contactId': disbursement.contact_id,
                    'disbursedId': disbursement.uuid,
                    'state': DisbursementStatus.REVERSED.value
                }
                DisbursementHandler.change_state(params, {})
                query_disbursement["flow_state__in"] = [
                    DisbursementStatus.REVERSED.value
                ]

            DisbursementQuerySet.update(
                query_disbursement,
                data_to_update_disbursement
            )

            if return_validation <= 0 and payments:
                release_capital = ReleaseCapital()
                release_capital.execute(disbursement.credit_line_id)
            else:
                data_to_update_credit_line = {
                    "amount_enabled": float(credit_line.amount_enabled) + total_return,
                    "balance": float(credit_line.balance) - total_return
                }
                CreditLinesQuerySet.update(
                    query_credit_line,
                    data_to_update_credit_line
                )

            # notifying disbursement creation
            # TODO validate information to send and eplace component call by class
            credit_line_updated = CreditLinesModel.find(query_credit_line)

            data_to_send = {
                "credit_line": credit_line.uid,
                "purchase_id": purchase_id,
                "return_value": total_return,
                "balance": credit_line_updated.amount_enabled,
                "date": get_now()
            }

            notify_sms.run(
                disbursement=format_mongo_object(disbursement),
                params={
                    "data_to_send": data_to_send
                }
            )

        credit_line = CreditLinesModel.find(query_credit_line)

        return {
            "credit_line": credit_line.uid,
            "purchase_id": purchase_id,
            "balance": credit_line.amount_enabled,
            "status": WaldosStatusResponse.APPROVED.value,
            "status_code": WaldosStatusCodeResponse.APPROVED.value,
            "created_at": str(disbursement.updated_at)
        }

    @staticmethod
    def validate_and_save_info_reverse(data: dict):
        """[summary]

        Args:
            request (dict): {
                "purchase_id": "12212",
                "products: [],
                "reverse_reference": DF34212
            }

        Returns:
            dict: [description]
        """
        purchase_id = data.get("purchase_id", None)
        reverse_reference = data.get("reverse_reference", None)
        news_products = data.get("products", [])

        query_disbursement = {
            "uid": purchase_id
        }
        disbursement = DisbursementQuerySet.find(query_disbursement)
        if not disbursement:
            raise DisbursementNotFound

        query_credit_line = {
            'id': disbursement.credit_line_id
        }
        credit_line = CreditLinesModel.find(query_credit_line)
        if not credit_line:
            raise CreditLineNotFound

        data_reverse = {
            "products": [],
            "disbursement": [],
            "credit_lines": []
        }

        for new_product in news_products:
            reference = new_product.get("reference", None)
            query_product = {
                "disbursement_uuid": disbursement.uuid,
                "reference": reference,
                "returned": 0
            }
            old_product = ExternalProductsQuerySet.find(query_product)
            if not old_product:
                raise ExternalProductNotFound(reference)

            old_quantity = old_product["quantity"]
            new_quantity = new_product.get("quantity", 0)

            if int(new_quantity) > int(old_quantity):
                raise ExternalProductNotAllowedReturn(reference)

            data_reverse["products"].append(old_product.to_mongo())

        data_reverse["disbursement"].append(disbursement.to_mongo())
        data_reverse["credit_lines"].append(credit_line.to_mongo())
        data_reverse["reference"] = reverse_reference
        data_reverse["disbursement_id"] = str(disbursement.id)

        ReverseModelQuerySet.save_record(data_reverse)

    @staticmethod
    def restore_info_reverse(data: dict):
        """[summary]

        Args:
            request (dict): {
                "purchase_id": "12212",
                "reverse_reference": DF34212
            }

        Returns:
            dict
        """
        purchase_id = data.get("purchase_id", None)
        reverse_reference = data.get("reverse_reference", None)

        query_disbursement = {
            "uid": purchase_id
        }
        disbursement = DisbursementQuerySet.find(query_disbursement)
        if not disbursement:
            raise DisbursementNotFound

        reverses = ReverseModelQuerySet.find_all_query({
            "disbursement_id": str(disbursement.id)
        })
        if not reverses:
            raise ReverseNotFound(reverse_reference)

        *_, last_reverse = reverses

        if last_reverse.reference != reverse_reference:
            raise ReverseNotLast(reverse_reference)

        # Restore information
        info_restore = (
            last_reverse.products +
            last_reverse.disbursement + 
            last_reverse.credit_lines
        )

        for data in info_restore:
            query = {"id": data.pop("_id")}
            if ExternalProductsQuerySet.find(query):
                ExternalProductsQuerySet.update(query, data)

            if CreditLinesQuerySet.find(query):
                CreditLinesQuerySet.update(query, data)

            if DisbursementQuerySet.find(query):
                DisbursementQuerySet.update(query, data)

        return {
            "message": f"data restored from reference {reverse_reference}",
            "status": WaldosStatusResponse.APPROVED.value,
            "status_code": WaldosStatusCodeResponse.APPROVED.value,
        }
