from os import environ
import uuid
from first import first
from config import settings
from app.core.common.helpers import get_base_records
from app.core.common.utils import get_now, format_mongo_object, format_value
from app.core.common.infraestructure.credit_process import CreditProccess
from app.core.common.enums import (
    CreditLineStatus,
    CreditLinesRequestStatus,
    DisbursementStatus,
    TypesCredit,
    CreditLinesRequestsType
)

from app.core.common.infraestructure.utils import (
    number_luhn,
    credit_line_utils
)
from app.core.common.infraestructure.queryset import (
    ContactQuerySet,
    CreditLinesQuerySet,
    PaymentRequestSqlQuerySet,
    ProductsQuerySet,
    PaymentsQuerySet,
    DisbursementQuerySet,
    CreditLinesRequestQuerySet,
    CreditRequestQuerySet
)
from app.core.common.exceptions import (
    ContactNotFound,
    CreditRequestNotFound,
    ProductNotFound,
    CreditLineExist,
    InvalidAmount,
    InvalidQuotas,
    CreditLineNotFound,
    UidIncorrect,
    CreditLineBlocked,
    PaymentDayInvalid,
    InvalidAmountAllowed,
    InvalidBase,
    BalanceNotZero,
    NotNumericUid,
    CreditUpdateRequestNotFound,
    CreditUpdateRequestNotAllowed,
    UpdateRequestTypeInvalid,
    AppRequired,
    CodesNotFound
)
from app.core.disbursement_request.components.handler import ComponentsHandler
from app.core.common.enums import NotificationType
from app.core.tracking.track_validator import validate_and_save_track


class CreditLineHandler:
    @staticmethod
    def get_credit_line(contact: object,
                        product: object,
                        add_filters=None) -> object:

        states = [CreditLineStatus.PAID.value, CreditLineStatus.REJECTED.value]

        filters = {
            'contact_id': str(contact),
            'product_id': str(product),
            'deleted_at': None
        }

        if add_filters:
            filters.update(add_filters)

        credit_line = CreditLinesQuerySet.check_if_exist(filters, states)

        return credit_line

    @staticmethod
    def validate_line(credit_line: str) -> dict:
        line = CreditLinesQuerySet.find({
            'uid': credit_line,
            'is_active': True,
            'deleted_at': None
        })

        if not line:
            raise CreditLineNotFound(credit_line)

        _, product, _ = get_base_records({
                "productId": line.product_id
        })

        obj_line = format_mongo_object(line, settings.KEYS_TO_OMIT_IN_CREDIT_LINE)
        obj_product = format_mongo_object(product)
        obj_line['product_type'] = obj_product.get('product_type', None).get('slug', None)

        return obj_line

    @staticmethod
    def get_line_by_product(contact_id: str,
                            product_uuid: str,
                            credit_request: str = '') -> dict:
        product = ProductsQuerySet.find({'uuid': product_uuid})

        if not product:
            raise ProductNotFound

        credit_line = CreditLineHandler \
            .get_credit_line(contact_id, product_uuid)

        if credit_request:
            query = {
                "credit_request_id": credit_request,
                "product_id": product_uuid
            }
            credit_line = CreditLinesQuerySet.check_if_exist(
                query,
                []
            )
        if not credit_line:
            raise CreditLineNotFound

        data = credit_line_utils.to_api(product['uuid'], credit_line)

        return data

    @staticmethod
    def get_line_by_credit_line_uid(credit_line_uid: str, contact_id: str) -> dict:
        if not credit_line_utils.uid_validation(credit_line_uid):
            raise UidIncorrect

        credit_line = CreditLinesQuerySet.get_by_contact_and_line({
            'uid': credit_line_uid,
            'contact_id': contact_id,
            'deleted_at': None
        })

        if not credit_line:
            raise CreditLineNotFound

        data = credit_line_utils \
            .to_api(credit_line.product_id, credit_line)

        return data

    @staticmethod
    def get_line_contact(contact_id: str, is_active: bool = True) -> dict:
        query = {'contact_id': contact_id}
        query['is_active'] = is_active

        credit_lines = CreditLinesQuerySet.get_by_contact(query)

        if not credit_lines:
            raise CreditLineNotFound

        all_credit_line = {}

        for credit in credit_lines:
            line = credit_line_utils.to_api(credit.product_id, credit)
            key_line = first(line.keys())
            value_line = first(line.values())
            all_credit_line[key_line] = value_line

        return all_credit_line

    @staticmethod
    def get_line(params: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                }
            data (dict): {
                'product': '', <- optinal
                'credit_line': 'uid' <- optinal
            }

        Returns:
            dict
        """
        contact, _, _ = get_base_records(params)
        product_uuid = params.get('params', {}).get('product', '')
        credit_line_uid = params.get('params', {}).get('credit_line', '')
        credit_request = params.get('params', {}).get('credit_request', '')

        if product_uuid:
            data = CreditLineHandler.get_line_by_product(
                contact['id'],
                product_uuid,
                credit_request
            )
        elif credit_line_uid:
            data = CreditLineHandler.get_line_by_credit_line_uid(
                credit_line_uid,
                contact['id']
            )
        else:
            is_active = True

            if "is_active" in params.get('params', {}):
                is_active = params.get('params', {}).get("is_active")
                is_active = True if str(
                    is_active).lower() == "true" else False

            data = CreditLineHandler.get_line_contact(
                contact['id'],
                is_active
            )

        return data

    @staticmethod
    def create(params: dict, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111',
                    'productId' str: '111'
                }
            data (dict): {
                'amount': '',
                'max_quotas_allowed': '',
                'code': ''
            }

        Returns:
            dict
        """
        contact, product, _ = get_base_records(params)
        credit_line = CreditLineHandler \
            .get_credit_line(contact['id'], product['uuid'],
                             params.get('filters', None))

        if credit_line:
            raise CreditLineExist

        base_validator = credit_line_utils.valid_base(
            data.get('amount'),
            product['min_loan_value'],
            product['max_loan_value'])

        if not base_validator:
            raise InvalidAmount

        quotas_validator = credit_line_utils.valid_quotas(
            data.get('max_quotas_allowed'),
            product['min_quotas'],
            product['max_quotas'])

        if not quotas_validator:
            raise InvalidQuotas

        info_credit_request = data.get("info_credit_request", {})
        if not info_credit_request:
            info_credit_request = data.get("credit_request", {})

        if info_credit_request:
            credit_request = CreditRequestQuerySet.find({
                "code": info_credit_request.get("code", None)
            })

            if not credit_request:
                _ = CreditRequestQuerySet.save_data(info_credit_request)

        credit_request = CreditProccess.find_and_save_credit_request(
            data.get('credit_request_id', None), info_credit_request)

        uids_mongo = CreditLinesQuerySet \
            .filter_records({}, {'uid'})

        uid = number_luhn.get_number(product['num_prefix'], uids_mongo)

        credit_line_data = {
            'uuid': str(uuid.uuid4()),
            'uid': uid,
            'contact_id': str(contact['id']),
            'product_id': str(product['uuid']),
            'is_active': True,
            'is_blocked': False,
            'state': CreditLineStatus.ALLOWED.value,
            'payment_day': 1,
            'base': data.get('amount'),
            'amount_allowed': data.get('amount'),
            'amount_enabled': data.get('amount'),
            'balance': 0,
            'max_quotas_allowed': data.get('max_quotas_allowed'),
            'credit_request_id': credit_request["code"],
            'valid_till': (credit_request.valid_till
                           if 'valid_till' in credit_request else None),
            'created_at': get_now(),
            'updated_at': get_now(),
            'deleted_at': None
        }
        record = CreditLinesQuerySet.save_record(credit_line_data)

        # Send WebHook
        extra_information_webhook = CreditLineHandler.get_line({
            'contactId': str(contact['id'])
        })
        extra_information_webhook[product['uuid']]['credit_line'] = str(uid)
        ComponentsHandler(
            notification_types=[
                NotificationType.WEBHOOK_CREDIT_LINE_CREATION.value,
                NotificationType.EMAIL_CREDIT_LINE_CREATED.value,
                NotificationType.ALERT_CREDIT_CREATED.value

            ],
            credit_line=record,
            extra_information=extra_information_webhook
        ).run()

        return record

    @staticmethod
    def update_credit_line(params: dict, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111',
                    'productId' str: '111'
                }
            data (dict): {
                'payment_day': 20,
                'max_quotas_allowed': 1,
                'is_active': True,
                'amount_allowed': 1000000,
                'base': 200000
            }

        Returns:
            dict
        """
        contact, product, _ = get_base_records(params)

        credit_line = CreditLineHandler \
            .get_credit_line(contact['id'], product['uuid'])

        if not credit_line:
            raise CreditLineNotFound
        elif credit_line_utils.valid_is_blocked(credit_line):
            raise CreditLineBlocked

        data_to_update = {}
        rule_update = CreditLineHandler.rule_validation(data, credit_line)
        data_to_update.update(rule_update)
        amount_to_update = CreditLineHandler \
            .amount_validation(data, credit_line)
        data_to_update.update(amount_to_update)

        if not data_to_update:
            return {}

        data_to_update['updated_at'] = get_now()

        CreditLinesQuerySet.update({'uuid': credit_line.uuid}, data_to_update)

        return {'uid': credit_line.uuid}

    @staticmethod
    def update_line(params: dict, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'creditLine': 111
                }
            data (dict): {
                'payment_day': 20,
                'max_quotas_allowed': 1,
                'is_active': True,
                'amount_allowed': 1000000,
                'base': 200000
            }

        Returns:
            dict
        """
        credit_line_uid = params['creditLine']

        if not credit_line_uid.isdigit():
            raise NotNumericUid

        if not credit_line_utils.uid_validation(credit_line_uid):
            raise UidIncorrect

        credit_line = CreditLinesQuerySet \
            .get_by_line({'uid': credit_line_uid, 'deleted_at': None})

        if not credit_line:
            raise CreditLineNotFound

        elif credit_line_utils.valid_is_blocked(credit_line):
            raise CreditLineBlocked

        data_to_update = {}
        rule_update = CreditLineHandler.rule_validation(data, credit_line)
        data_to_update.update(rule_update)
        amount_to_update = CreditLineHandler \
            .amount_validation(data, credit_line)
        data_to_update.update(amount_to_update)

        if not data_to_update:
            return {}

        data_to_update['updated_at'] = get_now()

        CreditLinesQuerySet.update({'uuid': credit_line.uuid}, data_to_update)

        return {'uid': credit_line.uuid}

    @staticmethod
    @validate_and_save_track
    def delete_credit_line_payments_and_disbursements(
            params: dict,
            _: dict) -> dict:
        contact_id = params.get('contactId')

        contact = ContactQuerySet.find({
            'document': contact_id,
            'deleted_at': None
        })

        if not contact:
            raise ContactNotFound(contact_id)

        disbursements = DisbursementQuerySet.find_all({
            'contact_id': contact['id'],
            'deleted_at': None,
            'is_active': True
        })

        credit_lines = CreditLinesQuerySet.find_all({
            'contact_id': contact['id'],
            'deleted_at': None,
            'is_active': True
        })

        payment_requests = PaymentRequestSqlQuerySet.find_all_by_query({
            'contact_id': contact['id'],
            'deleted_at': None,
        })

        data = {
            'deleted_at': get_now(),
            'is_active': False
        }

        res = {
            'message': 'Success'
        }

        if disbursements:
            all_disbursements = []
            for disbursement in disbursements:
                DisbursementQuerySet.update({'uuid': disbursement.uuid}, data)
                all_disbursements.append(disbursement.uuid)
            res['disbursements_uid'] = all_disbursements

        if credit_lines:
            all_credit_lines = []
            for credit_line in credit_lines:
                CreditLinesQuerySet.update({'uuid': credit_line.uuid}, data)
                all_credit_lines.append(credit_line.uuid)
            res['credit_line_uid'] = all_credit_lines

        all_payments_uuid = []
        if payment_requests:
            all_payment_requests = []
            for payment_request in payment_requests:
                all_payment_requests.append(payment_request.uuid)
                payments = PaymentsQuerySet.find_all({
                    'payment_request_id': payment_request.id,
                    'deleted_at': None
                })
                for payment in payments:
                    all_payments_uuid.append(payment['uuid'])
                    PaymentsQuerySet.update({'uuid': payment['uuid']}, {
                                            'deleted_at': get_now()})
                PaymentRequestSqlQuerySet.update({'uuid': payment_request.uuid}, {
                                                 'deleted_at': get_now()})

            res['payment_requests_uid'] = all_payment_requests
            res['payments_uid'] = all_payments_uuid

        return res

    @staticmethod
    def delete_credit_line(params: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'creditLine': 111,
                    'contactId': 111
                }

        Returns:
            dict
        """
        contact, _, _ = get_base_records(params)
        credit_line_uid = params.get('creditLine')

        credit_line = CreditLinesQuerySet.get_by_contact_and_line({
            'uid': credit_line_uid,
            'contact_id': contact['id'],
            'deleted_at': None
        })

        if not credit_line:
            raise CreditLineNotFound

        if credit_line_utils.valid_balance(credit_line):
            raise BalanceNotZero

        data = {
            'is_active': False,
            'deleted_at': get_now()
        }

        CreditLinesQuerySet.update({'uuid': credit_line.uuid}, data)

        return {'uid': credit_line.uuid}

    @staticmethod
    def rule_validation(data: dict, credit_line: object) -> dict:
        data_to_update = {}
        payment_day = data.get('payment_day')
        max_quotas_allowed = data.get('max_quotas_allowed')
        is_active = data.get('is_active')

        if payment_day:
            day_validator = credit_line_utils.valid_days(payment_day)

            if not day_validator:
                raise PaymentDayInvalid

            data_to_update['payment_day'] = str(day_validator)

        if max_quotas_allowed:
            product = ProductsQuerySet.find({'uuid': credit_line.product_id})

            quota_validator = credit_line_utils.valid_quotas(
                max_quotas_allowed,
                product.min_quotas,
                product.max_quotas)

            if not quota_validator:
                raise InvalidQuotas

            data_to_update['max_quotas_allowed'] = quota_validator

        if is_active:
            is_active = True if str(is_active).lower() == 'true' else False
            data_to_update['is_active'] = is_active

        return data_to_update

    @staticmethod
    def amount_validation(data: dict, credit_line: object) -> dict:
        data_to_update = {}
        amount_allowed = data.get('amount_allowed')
        base = data.get('base')
        product = ProductsQuerySet.find({'uuid': credit_line.product_id})

        if amount_allowed:
            amount_allowed_validator = credit_line_utils.valid_amount_allowed(
                amount_allowed,
                product['min_loan_value'],
                product['max_loan_value'],
                credit_line)

            if not amount_allowed_validator:
                raise InvalidAmountAllowed

            data_to_update['amount_allowed'] = (
                amount_allowed_validator['allowed'])

            data_to_update['amount_enabled'] = (
                amount_allowed_validator['enabled'])

        if base:
            base_validator = credit_line_utils.valid_base(
                base,
                product['min_loan_value'],
                product['max_loan_value'])

            if not base_validator:
                raise InvalidBase

            data_to_update['base'] = base_validator

        return data_to_update

    @staticmethod
    def credit_lines(data: dict) -> object:
        """_summary_
        Args:
            data (dict): {
                uid = str
                contact_id = str
                product_id = str
            }
        Returns:
            dict
        """
        contact = None
        product = None
        if "contact_id" in data:
            contact, _, _ = get_base_records({
                "contactId": data.pop("contact_id")
            })

        if "product_id" in data:
            _, product, _ = get_base_records({
                "productId": data.pop("product_id")
            })

        query_credit_line = {}
        if contact:
            query_credit_line["contact_id"] = str(contact['id'])
        if product:
            query_credit_line["product_id"] = product['uuid']
        if "credit_line_uid" in data:
            query_credit_line["uid"] = data.pop("credit_line_uid")
        if "credit_line_uuid" in data:
            query_credit_line["uuid"] = data.pop("credit_line_uuid")
        if "credit_request" in data:
            query_credit_line["credit_request_id"] = data.pop("credit_request")

        params_paginator = {
            "perPage": int(data.pop("perPage", 10)),
            "pageNumber": int(data.pop("pageNumber", 1)),
            "orderBy": data.pop('orderBy', 'created_at')
        }

        query_credit_line.update(data)

        # Info pagination
        info_credit_lines = CreditLinesQuerySet.find_and_return_paginator(
            params_paginator,
            query_credit_line
        )
        credit_lines = info_credit_lines.get("credit_lines", None)
        if not credit_lines:
            return {
                "data": [],
                "pagination": info_credit_lines["pagination"],
            }
        # Data return --------------------------------------------------------
        list_credit_lines = []
        for credit_line in credit_lines:
            credit_line = format_mongo_object(credit_line)
            contact, product, _ = get_base_records({
                "productId": credit_line["product_id"],
                "contactId": credit_line["contact_id"]
            })
            info_credit = CreditLineHandler.get_payments_and_quotas_late(
                str(credit_line["id"])
            )
            last_update_date = None
            last_update = CreditLinesRequestQuerySet.find({
                "credit_line_uid": credit_line["uid"]}
            )
            if last_update:
                last_update_date = str(last_update.updated_at)

            list_credit_lines.append({
                "credit_type": product["product_type"].get("slug", ""),
                "contact": contact["document"],
                "uid": credit_line.get("uid"),
                "uuid": credit_line.get("uuid"),
                "payments": len(info_credit["payments"]),
                "payments_late": len(info_credit["quotas_late"]),
                "is_active": credit_line["is_active"],
                "created_at": credit_line["created_at"],
                "state": credit_line["state"],
                "is_blocked": credit_line["is_blocked"],
                "credit_request": credit_line["credit_request_id"],
                "latest_update_amount": last_update_date
            })

        return {
            "data": list_credit_lines,
            "pagination": info_credit_lines["pagination"],
        }

    @staticmethod
    def get_payments_and_quotas_late(
            credit_line_id: str) -> dict:

        data_return = {
            "quotas_late": [],
            "payments": [],
        }
        disbursements = DisbursementQuerySet.find_all({
            "credit_line_id": credit_line_id})
        if not disbursements:
            return data_return

        payments = PaymentsQuerySet.find_payments_by_disbursements_ids({
            "disbursements_ids": [str(disbursement.id) for
                                  disbursement in disbursements],
            "params": {
                "perPage": 200
            }
        })
        disbursements_id = [disbursement.id for disbursement in disbursements]
        disbursements = DisbursementQuerySet.find_all({
            "id__in": disbursements_id,
            "quotas__is_late": 1
        })
        total_quotas = []
        for disbursement in disbursements:
            quotas_lates = list(
                filter(lambda d: d["is_late"] == 1, disbursement.quotas))
            total_quotas += quotas_lates

        data_return["payments"] = payments.get("payments", [])
        data_return["quotas_late"] = total_quotas

        return data_return

    @staticmethod
    def update_request(data: dict) -> object:
        email = data.get("email", None)
        amount = float(data.get("amount", 0))
        type_request = data.get("type_request", None)
        credit_line_uid = data.get("credit_line_uid", None)

        credit_line = CreditLinesQuerySet.find({
            "uid": credit_line_uid
        })
        if not credit_line:
            raise CreditLineNotFound

        _, product, _ = get_base_records({
            "productId": credit_line.product_id
        })

        prod_type = product["product_type"].get("slug", {})
        if prod_type != TypesCredit.ROTATIVO.value:
            raise CreditUpdateRequestNotAllowed

        uids_mongo = CreditLinesRequestQuerySet\
            .filter_records({}, {'uid'})

        uid = number_luhn.get_number(product['num_prefix'], uids_mongo)

        credit_line_request = CreditLinesRequestQuerySet.save_record({
            "uid": uid,
            "email": email,
            "amount": amount,
            "type_request": type_request,
            "note": data.get("note", ""),
            "status": CreditLinesRequestStatus.PENDING.value,
            "credit_line_uid": credit_line_uid
        })

        return {
            "uid": credit_line_request.uid,
            "email": credit_line_request.email,
            "amount": credit_line_request.amount,
            "credit_current_amount": credit_line_request.current_amount,
            "note": credit_line_request.note,
            "type_request": credit_line_request.type_request,
            "status": CreditLinesRequestStatus.PENDING.value,
            "credit_line_uid": credit_line_request.credit_line_uid,
            "created_at": credit_line_request.created_at
        }

    @staticmethod
    def put_update_request(uid, data: dict) -> object:
        amount = float(data.get("amount", 0))
        email = data.get("email", None)
        type_request = data.get("type_request", None)
        note = data.get("note", None)

        request = CreditLinesRequestQuerySet.find({
            "uid": uid,
            "status": CreditLinesRequestStatus.PENDING.value
        })
        if not request:
            raise CreditUpdateRequestNotFound(uid)

        general_data = {
            "amount": amount,
            "email": email,
            "type_request": type_request,
            'created_at': get_now()
        }
        if note:
            general_data["note"] = note

        updates = request.updates
        updates.append(general_data)
        data_to_requests = {
            "updates": updates
        }
        general_data.pop("created_at")
        data_to_update = {**data_to_requests, **general_data}

        credit_line_request = CreditLinesRequestQuerySet.update({
            "uid": uid
        }, data_to_update)

        return {
            "uid": credit_line_request.uid,
            "email": credit_line_request.email,
            "amount": credit_line_request.amount,
            "note": credit_line_request.note,
            "credit_current_amount": credit_line_request.current_amount,
            "type_request": credit_line_request.type_request,
            "status": credit_line_request.status,
            "credit_line_uid": credit_line_request.credit_line_uid,
            "created_at": str(credit_line_request.created_at),
            "updated_at": str(credit_line_request.updated_at)
        }

    @staticmethod
    def get_update_requests(data: dict) -> dict:
        query_credit_lines_request = {}
        fields_to_find = ["uid", "email",
                          "type_request", "status",
                          "credit_line_uid"]

        for field in fields_to_find:
            if field in data:
                query_credit_lines_request[field] = data.pop(field)

        info = CreditLinesRequestQuerySet.find_and_return_paginator(
            data,
            query_credit_lines_request
        )
        credit_lines_requests = info.get("credit_lines_requests", None)

        list_credit_lines_requests = []
        for credit_line_request in credit_lines_requests:
            credit_line = CreditLinesQuerySet.find({
                "uid": credit_line_request.credit_line_uid
            })
            if not credit_line:
                continue

            list_credit_lines_requests.append({
                "uid": credit_line_request.uid,
                "email": credit_line_request.email,
                "amount": credit_line_request.amount,
                "note": credit_line_request.note,
                "credit_current_amount": credit_line_request.current_amount,
                "type_request": credit_line_request.type_request,
                "status": credit_line_request.status,
                "credit_line_uid": credit_line_request.credit_line_uid,
                "credit_request": credit_line.credit_request_id,
                "created_at": str(credit_line_request.created_at),
                "updated_at": str(credit_line_request.updated_at)
            })

        return {
            "data": list_credit_lines_requests,
            "pagination": info["pagination"],
        }

    @staticmethod
    def update_request_apply(update_request_uid: str, data: dict) -> dict:
        """

        Args:
            update_request_uid (str): 1213212

        Returns:
            dict: update request dict
        """
        status = data.get("status")
        email = data.get("email")
        note = data.get("note")
        request = CreditLinesRequestQuerySet.find({
            "uid": update_request_uid,
            "status": CreditLinesRequestStatus.PENDING.value
        })
        if not request:
            raise CreditUpdateRequestNotFound(update_request_uid)

        credit_line = CreditLinesQuerySet.find(
            {"uid": request.credit_line_uid})

        if not credit_line:
            raise CreditLineNotFound

        params = {
            'contactId': str(credit_line.contact_id),
            'productId': str(credit_line.product_id),
        }
        if status == CreditLinesRequestStatus.ACCEPTED.value:
            type_request = CreditLinesRequestsType.INCREASE_ES.value
            if request.type_request == CreditLinesRequestsType.DECREASE.value:
                amount = float(credit_line.amount_allowed) - \
                    float(request.amount)
                type_request = CreditLinesRequestsType.DECREASE_ES.value

            elif request.type_request == CreditLinesRequestsType.INCREASE.value:
                amount = float(credit_line.amount_allowed) + \
                    float(request.amount)
            else:
                raise UpdateRequestTypeInvalid

            CreditLineHandler.update_credit_line(
                params, {"amount_allowed": amount})

            # NOTIFICATION
            first_app = DisbursementQuerySet.find({
                'contact_id': str(credit_line.contact_id),
                'product_id': str(credit_line.product_id),
            })
            ComponentsHandler(
                notification_types=[
                    NotificationType.EMAIL_QUOTA_INCREASE_APPROVED.value],
                extra_information={
                    'type_petition': type_request,
                    'view_request_link': environ.get(
                        "REQUEST_DETAILS_QUOTA_INCREASE", None),
                    'old_amount': format_value(credit_line.amount_allowed),
                    'agent': request.email,
                    'new_amount': format_value(amount),
                },
                disbursement=first_app,
                credit_line=credit_line
            ).run()

        general_data = {
            "type_request": request.type_request,
            "status": status,
            "email": email,
            'created_at': get_now()
        }
        if note:
            general_data["note"] = note

        updates = request.updates
        updates.append(general_data)
        data_to_requests = {
            "updates": updates
        }
        general_data.pop("created_at")
        data_to_update = {**data_to_requests, **general_data}

        credit_line_request = CreditLinesRequestQuerySet.update({
            "uid": request.uid
        }, data_to_update)

        return {
            "uid": credit_line_request.uid,
            "email": credit_line_request.email,
            "amount": credit_line_request.amount,
            "credit_current_amount": credit_line_request.current_amount,
            "type_request": credit_line_request.type_request,
            "status": credit_line_request.status,
            "note": credit_line_request.note,
            "credit_line_uid": credit_line_request.credit_line_uid,
            "created_at": str(credit_line_request.created_at),
            "updated_at": str(credit_line_request.updated_at)
        }

    @staticmethod
    def update_credit_line_on_demand(credit_line_uid: str, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111',
                    'productId' str: '111'
                }
            data (dict): {
                'payment_day': 20,
                'max_quotas_allowed': 1,
                'is_active': True,
                'amount_allowed': 1000000,
                'base': 200000
            }

        Returns:
            dict
        """
        query = {
            "uuid": credit_line_uid
        }

        credit_line = CreditLinesQuerySet.find(query)
        if not credit_line:
            raise CreditLineNotFound

        if not data:
            return {'msg': "Required data"}

        data['updated_at'] = get_now()
        CreditLinesQuerySet.update({'uuid': credit_line.uuid}, data)
        return {'uid': credit_line.uuid}

    @staticmethod
    def applications_constants(
        app_type: str,
        params: dict = {},
        credit_lines_codes={}
    ) -> dict:
        """_summary_

        Args:
            params (dict, optional): _description_. Defaults to {}.

        Returns:
            dict: _description_
        """
        type_apps_allowed = {
            "credit_lines": CreditLineHandler.credit_lines_constants,
            "disbursements": CreditLineHandler.disbursements_constants
        }
        data = type_apps_allowed.get(app_type, None)
        if not data:
            raise AppRequired(app_type)

        base_disbursement_query = {
            "is_active": True,
            "flow_state__in": [
                DisbursementStatus.INIT.value,
                DisbursementStatus.READY_TO_DISBURSE.value,
                DisbursementStatus.DISBURSED.value
            ],
            "concept__nin": "simulate_disbursement",
            "calculator_config__version_calculator__exists": True,
            "calculator_config__version_calculator__ne": {}
        }

        query_params = {}
        general_keys = {}
        for key, value in params.items():
            if key in settings.PARAMS_PAGINATOR:
                query_params[key] = value

            if key in ["uuid", "uid"]:
                general_keys[key] = value

        if credit_lines_codes:
            general_keys["credit_request_id__in"] = credit_lines_codes
        return data(params, general_keys, base_disbursement_query)

    @staticmethod
    def credit_lines_constants(
        query_params: dict,
        credit_line_query: dict = {},
        base_disbursement_query: dict = {}
    ) -> dict:
        """_summary_

        Args:
            query_params (dict): _description_
            query (dict, optional): _description_. Defaults to {}.
            disbursement_query (dict, optional): _description_. Defaults to {}.

        Returns:
            dict: _description_
        """
        credit_line_query["is_active"] = True
        if not credit_line_query.get("credit_request_id__in", None):
            requet_query = {
                "product_config__calculator_config__version_information__exists": True,
                "product_config__calculator_config__version_information__ne": {}
            }
            codes = CreditRequestQuerySet.find_all_codes(requet_query)
            credit_line_query["credit_request_id__in"] = codes

        info = CreditLinesQuerySet.find_and_return_paginator(
            query_params,
            credit_line_query
        )
        data_credit_line = {}
        for credit_line in info["credit_lines"]:
            credit_request = CreditRequestQuerySet.find({
                "code": credit_line.credit_request_id
            })
            if not credit_request:
                raise CreditRequestNotFound(credit_line.credit_request_id)

            data_credit_line[credit_line.uid] = {
                "type": "credit_lines",
                "configuration": credit_request.product_config.get("charges", {})
            }
            base_disbursement_query["credit_line_id"] = str(credit_line.id)
            disbursements = DisbursementQuerySet.find_all(
                base_disbursement_query)
            for disbursement in disbursements:
                data_credit_line[disbursement.uid] = {
                    "uid": disbursement.uid,
                    "type": "disbursements",
                    "configuration": disbursement.calculator_config.get(
                        "charges", {})
                }
        return {
            "data": data_credit_line,
            "pagination": info["pagination"]
        }

    @staticmethod
    def disbursements_constants(
        query_params: dict,
        query: dict = {},
        disbursement_query: dict = {}
    ) -> dict:
        """_summary_

        Args:
            query_params (dict): _description_
            query (dict): _description_
            disbursement_query (dict): _description_

        Returns:
            dict: _description_
        """
        data_disbursement = {}
        query.update(disbursement_query)
        query_params["perPage"] = 100
        info = DisbursementQuerySet.find_and_return_paginator(
            query_params,
            query
        )
        for disbursement in info["disbursements"]:
            data_disbursement[disbursement.uid] = {
                "type": "disbursements",
                "configuration": disbursement.calculator_config.get(
                    "charges", {})
            }
        return {
            "data": data_disbursement,
            "pagination": info["pagination"]
        }

    @staticmethod
    def all_applications_constants(product_uuid: str, params: dict = {}) -> dict:
        base_disbursement_query = {
            "product_config__calculator_config__version_information__exists": True,
            "product_config__calculator_config__version_information__ne": {},
            "product_uuid": product_uuid
        }
        codes = CreditRequestQuerySet.find_all_codes(base_disbursement_query)
        if not codes:
            raise CodesNotFound(product_uuid)

        return CreditLineHandler.applications_constants(
            app_type="credit_lines",
            params=params,
            credit_lines_codes=codes
        )
