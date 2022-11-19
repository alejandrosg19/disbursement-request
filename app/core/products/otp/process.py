from config import redis, logger
from config.settings import REDIS_OTP_KEY
from app.core.common.enums import (
    OtpTypes, TypesCredit, NotificationType
)
from app.core.common.helpers import get_base_records
from app.core.payments.release_capital import ReleaseCapital
from app.core.disbursement_request.helpers import get_capital_paid
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.disbursement_request.components.handler import ComponentsHandler
from app.api.v1.messages_handler import message_handler
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    CreditLinesModel,
    ExternalProductsQuerySet,
    ProductsQuerySet,
    ReverseModelQuerySet,
    PaymentsQuerySet,
    CreditRequestQuerySet
)

from app.core.common.exceptions import (
    InvalidOtp,
    DataOtpNotFound,
    CreditLineNotFound,
    NotDisbursementWithCodeOTP,
    DisbursementNotFound,
    GeneralMissingParameter,
    ReverseAlreadyApplied,
    ReverseNotFound,
    ReverseNotLast,
    AmountReturnedExceeds,
    AmountReturnedNegative,
    ProductNotFound,
    PurchaseNotAllowed
)
from app.core.common.enums import (
    PurchaseProcessStatusResponse,
    PurchaseProcessStatusCodeResponse,
    OtpStatusCodeResponse,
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
from app.core.common.infraestructure.credit_process import CreditProccess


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
        logger.info("Llega INF otp: {}".format(data))
        ttl = data.pop("ttl", 0)

        if len(data) < 2 or not data:
            raise InvalidOtp

        code_otp = data.get("code_otp", None)
        otp_info = data.get("otp_info", None)
        validate_otp = data.get("validate_otp", 1)

        validate_and_save_otp.delay(
            code_otp,
            otp_info,
            ttl=ttl,
            validate_otp=validate_otp
        )

        return {
            "message": "code otp will be validated",
            "status_code": OtpStatusCodeResponse.VALIDE_CODE.value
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
        logger.info("PROCESANDO WALDOS: {}".format(info_transaction))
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

        product = ProductsQuerySet.find({"uuid": credit_line.product_id})
        if not product:
            raise ProductNotFound

        prod_type = product["product_type"].get("slug", {})
        if prod_type == TypesCredit.ORDINARY.value:
            if amount != float(credit_line.amount_enabled):
                logger.error("ERROR OTP {}".format(info_transaction))
                raise PurchaseNotAllowed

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
        _ = CreditProccess.find_and_save_credit_request(
            credit_line.credit_request_id)
        automatic_transitions = DisbursementHandler.get_transitions(
            credit_line.credit_request_id
        )
        disbursement = OtpProcess.create_disbursement(credit_line, data)

        # updating otp code status to used ______________________________
        update_otp_code_status.delay(otp_code, OtpTypes.USED.value)

        for disbursement_uuid, app in disbursement.items():
            disbursement_uid = app.get('uid', None)
            continue

        disbursement = disbursement[disbursement_uuid]

        params = {
            'contactId': credit_line.contact_id,
            'disbursedId': disbursement_uuid,
            'state': ''
        }
        data = {
            'startDate': get_now(True),
            "reason": "Disbursed"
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
            "contactId": credit_line.contact_id,
            "productId": credit_line.product_id
        }

        contact, product, _ = get_base_records(params)

        credit_line = CreditLinesQuerySet \
            .get_by_line({'uid': credit_line_uid, 'deleted_at': None})

        # Notifying sms
        disbursement = DisbursementQuerySet.find({"uuid": disbursement_uuid})
        credit_request = CreditRequestQuerySet.find(
            {"code": credit_line.credit_request_id})

        ComponentsHandler(
            # notification_types=[
            #     NotificationType.SMS_SUCCESSFUL_PURCHASE.value],
            notification_types=[],
            extra_information={
                'contact': credit_request.contact,
                'product': format_mongo_object(product),
                "product_secondary_name": message_handler('MSG_WALDOS_PAY'),
                "purchase_location": info_transaction.get("store", None)
            },
            disbursement=disbursement
        ).run()

        return {
            "customer_name": contact.get("name"),
            "credit_line": credit_line.uid,
            "purchase_id": disbursement_uid,
            "balance": credit_line.amount_enabled,
            "status": PurchaseProcessStatusResponse.APPROVED.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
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

        credit_line = CreditLinesModel.find(
            {'id': disbursement.credit_line_id})

        contact, product, _ = get_base_records({
            'contactId': disbursement.contact_id,
            "productId": credit_line.product_id
        })

        # NOTIFICATIONS
        credit_request = CreditRequestQuerySet.find(
            {"code": credit_line.credit_request_id
             })
        ComponentsHandler(
            notification_types=[
                # NotificationType.SMS_FULL_REFUND.value,
                NotificationType.EMAIL_PARTIAL_REFUND.value
            ],
            extra_information={
                'contact': credit_request.contact,
                'product': format_mongo_object(product),
                "product_secondary_name": message_handler('MSG_WALDOS_PAY'),
                "total_return": float(disbursement.principal),
                "purchase_location": disbursement.meta_info.get("store", "-"),
                "date_return": get_now()

            },
            disbursement=disbursement
        ).run()

        response = {
            'customer_name': contact['name'],
            'credit_line': credit_line.uuid,
            'purchase_id': disbursement.uuid,
            'balance': credit_line.amount_enabled,
            "status": PurchaseProcessStatusResponse.APPROVED.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
            'created_at': get_now()
        }

        return response

    @staticmethod
    def items_return(data: object) -> dict:
        """[summary]
        Args:
            data (object): {
                "purchase_id": "333",
                "reverse_reference": "ABC1234",
                "total_value": 222,
                "meta":{"dd":1}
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
        total_return = float(data.get("total_value", 0))
        meta = data.get("meta", {})
        meta["total_value"] = total_return

        query_disbursement = {
            "uid": purchase_id
        }

        disbursement = DisbursementQuerySet.find(query_disbursement)
        if not disbursement:
            raise DisbursementNotFound

        if disbursement.flow_state == DisbursementStatus.REVERSED.value:
            return {
                "credit_line": "-",
                "purchase_id": purchase_id,
                "balance": "-",
                "status": PurchaseProcessStatusResponse.APPROVED.value,
                "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
                "created_at": str(disbursement.updated_at)
            }

        if disbursement.flow_state != DisbursementStatus.DISBURSED.value:
            raise DisbursementNotFound

        if total_return < 0:
            raise AmountReturnedNegative

        principal = float(disbursement['principal'])
        remained = principal - total_return
        if remained < 0:
            raise AmountReturnedExceeds

        query_credit_line = {
            'id': disbursement.credit_line_id
        }
        credit_line = CreditLinesModel.find(query_credit_line)

        reverse_reference = data.get("reverse_reference", {})
        if not reverse_reference:
            raise GeneralMissingParameter("reverse_reference")

        reverse = ReverseModelQuerySet.find({
            "reference": reverse_reference
        })
        if reverse:
            raise ReverseAlreadyApplied(reverse_reference)

        OtpProcess.validate_and_save_info_reverse({
            "purchase_id": purchase_id,
            "reverse_reference": reverse_reference,
            "meta": meta
        })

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

            # Notifying partial return
            params = {
                "productId": credit_line.product_id
            }

            _, product, _ = get_base_records(params)
            store = data.get("meta", {}).get("store", "")
            credit_request = CreditRequestQuerySet.find(
                {"code": credit_line.credit_request_id
                 })

            ComponentsHandler(
                notification_types=[
                    # NotificationType.SMS_PARTIAL_REFUND.value,
                    NotificationType.EMAIL_PARTIAL_REFUND.value
                ],
                extra_information={
                    'contact': credit_request.contact,
                    'product': format_mongo_object(product),
                    "product_secondary_name": message_handler('MSG_WALDOS_PAY'),
                    "purchase_location": store,
                    "total_return": total_return,
                    "date_return": get_now()
                },
                disbursement=disbursement
            ).run()

        credit_line = CreditLinesModel.find(query_credit_line)

        return {
            "credit_line": credit_line.uid,
            "purchase_id": purchase_id,
            "balance": credit_line.amount_enabled,
            "status": PurchaseProcessStatusResponse.APPROVED.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
            "created_at": str(disbursement.updated_at)
        }

    @staticmethod
    def validate_and_save_info_reverse(data: dict):
        """[summary]

        Args:
            request (dict): {
                "purchase_id": "12212",
                "reverse_reference": DF34212
            }

        Returns:
            dict: [description]
        """
        purchase_id = data.get("purchase_id", None)
        reverse_reference = data.get("reverse_reference", None)
        meta = data.get("meta", {})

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
            "disbursement": [],
            "credit_lines": []
        }
        data_reverse["disbursement"].append(disbursement.to_mongo())
        data_reverse["credit_lines"].append(credit_line.to_mongo())
        data_reverse["reference"] = reverse_reference
        data_reverse["disbursement_id"] = str(disbursement.id)

        if meta and type(meta) == dict:
            data_reverse["meta_info"] = meta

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
            last_reverse.products + last_reverse.disbursement + last_reverse.credit_lines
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
            "status": PurchaseProcessStatusResponse.APPROVED.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
        }
