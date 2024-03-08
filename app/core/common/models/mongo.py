import datetime
from app.core.common.infraestructure.s3_service_provider import (
    S3ServiceProvider
)
from app.core.common.transaction_notifications import (
    NotifyTransaction
)
from config.settings import (
    AWS,
    TIME_EXPIRE_TMP_DATA,
    TIME_EXPIRE_STORE_PREVIUS_DATA,
    TIME_EXPIRE_TMP_DATA_CREDIT_LINES
)
from app.core.common.utils import (
    get_date_from_str,
    get_now,
    meta_date,
    validate_date
)
import math
import json
from mongoengine import (
    # Models type
    Document,
    DynamicDocument,
    # Fields
    StringField,
    EmailField,
    IntField,
    BooleanField,
    FloatField,
    DictField,
    DecimalField,
    DateTimeField,
    ListField
)
from ..base_classes import BaseDocument
from app.core.common.enums import CreditLineStatus
from app.core.common.utils import format_mongo_object


class ProductsModel(DynamicDocument):

    @staticmethod
    def save_record(data):
        record = ProductsModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        record = ProductsModel.objects.filter(**query)
        return record[0] if record else []

    @staticmethod
    def find_all(format=False):
        records = ProductsModel.objects.all()
        if format:
            return records
        return json.loads(records.to_json()) if records else {}

    @staticmethod
    def find_all_query(query):
        record = ProductsModel.objects.filter(**query)
        return record if record else []

    @staticmethod
    def drop_collection():
        ProductsModel.objects().delete()


class DisbursementsModel(BaseDocument, Document):
    uid = StringField(unique=True)
    uuid = StringField(unique=True)
    contact_id = StringField()
    product_id = StringField()
    credit_line_id = StringField()
    policies = StringField()
    flow_state = StringField()
    flow_state_reason = StringField()
    request_date = DateTimeField(required=False)
    plan_start_date = DateTimeField(required=False)
    plan_finish_date = DateTimeField(required=False)
    quotas = ListField(required=False)
    calculator_config = DictField(required=False)
    contact_bank = DictField(required=False)
    contact_forms = DictField(required=False)
    concept = StringField(required=None)
    meta_info = DictField(required=False)
    principal = DecimalField()
    original_principal = FloatField(required=None)
    periods = IntField()
    period_type = StringField()
    days_late = IntField()
    is_active = BooleanField()
    otp_code = StringField(required=None)
    disbursement_proof = StringField(required=False)
    closed_at = DateTimeField(required=False)
    last_reverse_applied = StringField(required=None)
    payments_plan = ListField(required=False)

    @staticmethod
    def save_record(data):
        record = DisbursementsModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        record = DisbursementsModel.objects(**query).first()
        return record

    @staticmethod
    def find_all(query):
        record = DisbursementsModel.objects(**query)
        return record

    @staticmethod
    def filter_records(query, fields_to_get):
        uids = DisbursementsModel.objects(**query) \
            .only(*fields_to_get).exclude('id')
        json_data = uids.to_json()
        json_load = json.loads(json_data)
        return json_load

    @staticmethod
    def find_and_return_paginator(params_paginator, query) -> dict:
        # Get default params -------------------------------------------------
        query['deleted_at'] = None
        per_page = int(params_paginator.get("perPage", 15))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        disbursements = DisbursementsModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = DisbursementsModel.objects(**query).count()

        disbursements = disbursements if disbursements else []
        return {
            "disbursements": disbursements,
            "pagination": {
                "count": len(disbursements),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }

    @staticmethod
    def update(record, data):
        record = DisbursementsModel.objects(**record).modify(**data)
        NotifyTransaction.notify(record.reload())
        return record.reload()

    @staticmethod
    def find_order(query, order):
        disbursement = DisbursementsModel.objects(**query).order_by(order)
        return disbursement

    @staticmethod
    def save_meta(record, column, data):
        disbursement_id = record['id']
        file = data['file']
        filename = data['filename']
        file_path = f'{column}/{meta_date()}/{disbursement_id}/{filename}'
        bucket = AWS['disbursement_bucket']
        S3ServiceProvider.put_file(file, file_path, bucket)
        data_to_update = {
            "disbursement_proof": file_path
        }
        record = DisbursementsModel.objects(**record).modify(**data_to_update)
        return record.reload()

    @staticmethod
    def delete_all(query, fields_to_get={}):
        records = DisbursementsModel.objects(**query) \
            .only(*fields_to_get)

        records_dict = [format_mongo_object(record, [], fields_to_get)
                        for record in records]

        records.delete()

        return records_dict


class DisbursementHistoricalModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = DisbursementHistoricalModel(**data)
        record.save()
        return record


class CreditLinesModel(BaseDocument, Document):
    uuid = StringField()
    uid = StringField()
    contact_id = StringField()
    product_id = StringField()
    is_active = BooleanField()
    is_blocked = BooleanField()
    state = StringField()
    payment_day = IntField()
    base = FloatField()
    amount_allowed = FloatField()
    amount_enabled = FloatField()
    balance = FloatField()
    max_quotas_allowed = IntField()
    credit_request_id = StringField()
    valid_till = StringField()

    @staticmethod
    def save_record(data):
        record = CreditLinesModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def check_if_exist(query, states):
        credit_line = CreditLinesModel.objects(
            state__nin=states,
            **query
        )
        return credit_line[0] if credit_line else []

    @staticmethod
    def get_by_line(query):
        line = CreditLinesModel.objects(**query).first()
        return line

    @staticmethod
    def filter_records(query, fields_to_get):
        data = CreditLinesModel.objects(**query) \
            .only(*fields_to_get).exclude('id')
        json_data = data.to_json()
        json_load = json.loads(json_data)
        return json_load

    @staticmethod
    def get_by_contact_and_line(query):
        states = [CreditLineStatus.PAID.value, CreditLineStatus.REJECTED.value]
        credit_line = CreditLinesModel.objects(
            state__nin=states,
            **query
        )
        return credit_line[0] if credit_line else []

    @staticmethod
    def get_by_contact(query):
        states = [CreditLineStatus.PAID.value, CreditLineStatus.REJECTED.value]
        credit_line = CreditLinesModel.objects(
            state__nin=states,
            **query
        )
        return credit_line

    @staticmethod
    def update(record, data):
        record = CreditLinesModel.objects(**record).modify(**data)
        if record:
            record = record.reload()
            NotifyTransaction.notify(record)
        return record

    @staticmethod
    def states(state):
        state = str(state).lower()
        data = {
            'allowed': {
                'name': 'allowed',
                'descripcion': 'no blocking at all'
            },
            'late': {
                'name': 'late',
                'descripcion': 'client has lite payments'
            },
            'penalized': {
                'name': 'penalized',
                'descripcion': 'client is penalized'
            },
            'paid': {
                'name': 'paid',
                'descripcion': 'paid and disabled by product rules,'
                'product does not allow capital'
            },
            'rejected': {
                'name': 'rejected',
                'descripcion': 'the credit line was rejected'
            },
        }
        return (data[state]['name'] if state in data.keys() else None)

    @staticmethod
    def find(query):
        record = CreditLinesModel.objects.filter(**query).first()
        return record

    @staticmethod
    def find_all(query):
        record = CreditLinesModel.objects.filter(**query)
        return record

    @staticmethod
    def find_and_return_paginator(params_paginator, query) -> dict:
        # Get default params -------------------------------------------------
        per_page = int(params_paginator.get("perPage", 10))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        credit_lines = CreditLinesModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = CreditLinesModel.objects(**query).count()

        credit_lines = credit_lines if credit_lines else []
        return {
            "credit_lines": credit_lines,
            "pagination": {
                "count": len(credit_lines),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }


class CreditLinesRequestModel(BaseDocument, Document):
    uid = StringField(unique=True)
    email = StringField()
    amount = FloatField()
    type_request = StringField()
    status = StringField()
    credit_line_uid = StringField()
    note = StringField(required=False)
    updates = ListField(required=False)

    @property
    def current_amount(self):
        query = {"uid": self.credit_line_uid}
        credit_line = CreditLinesModel.objects.filter(**query).first()
        return credit_line.amount_allowed if credit_line else None

    @staticmethod
    def save_record(data):
        record = CreditLinesRequestModel(**data)
        record.save()
        return record

    @staticmethod
    def update(record, data):
        record = CreditLinesRequestModel.objects(**record).modify(**data)
        return record.reload()

    @staticmethod
    def find(query):
        record = CreditLinesRequestModel.objects.filter(**query).first()
        return record

    @staticmethod
    def find_and_return_paginator(params_paginator, query) -> dict:
        # Get default params -------------------------------------------------
        per_page = int(params_paginator.get("perPage", 10))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        credit_lines_requests = CreditLinesRequestModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = CreditLinesRequestModel.objects(**query).count()

        credit_lines_requests = credit_lines_requests if credit_lines_requests else []
        return {
            "credit_lines_requests": credit_lines_requests,
            "pagination": {
                "count": len(credit_lines_requests),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }

    @staticmethod
    def filter_records(query, fields_to_get):
        uids = CreditLinesRequestModel.objects(**query) \
            .only(*fields_to_get).exclude('id')
        json_data = uids.to_json()
        json_load = json.loads(json_data)
        return json_load


class CreditRequestModel(DynamicDocument):
    @staticmethod
    def find(query):
        record = CreditRequestModel.objects.filter(**query).first()
        return record

    @staticmethod
    def save_data(data):
        record = CreditRequestModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def delete(query):
        record = CreditRequestModel.objects(**query)
        if record:
            record.delete()

        return record

    @staticmethod
    def find_and_return_paginator(params_paginator, query, not_object=None) -> dict:
        # Get default params -------------------------------------------------
        query['deleted_at'] = None
        per_page = int(params_paginator.get("perPage", 15))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        credit_request = CreditRequestModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = CreditRequestModel.objects(**query).count()

        credit_request = credit_request if credit_request else []

        if credit_request and not_object:
            credit_request = [format_mongo_object(
                record) for record in credit_request]

        return {
            "credit_request": credit_request,
            "pagination": {
                "count": len(credit_request),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }

    @staticmethod
    def update(record, data):
        record = CreditRequestModel.objects(**record).modify(**data)
        NotifyTransaction.notify(record.reload())
        return record.reload()

    @staticmethod
    def find_all_codes_by_query(query):
        records = CreditRequestModel.objects.filter(**query)
        return [record.code for record in records]


class UpdateCreditRequestModel(BaseDocument, Document):
    uid = StringField()
    code_credit_request = StringField()
    status = StringField()
    data_to_update = DictField()
    previous_credit_request = DictField()

    @staticmethod
    def save_record(data):
        record = UpdateCreditRequestModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        record = UpdateCreditRequestModel.objects.filter(**query).first()
        return record

    @staticmethod
    def find_and_return_paginator(params_paginator, query, not_object=None) -> dict:
        # Get default params -------------------------------------------------
        query['deleted_at'] = None
        per_page = int(params_paginator.get("perPage", 15))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        update_requests = UpdateCreditRequestModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = UpdateCreditRequestModel.objects(**query).count()

        update_requests = update_requests if update_requests else []

        if update_requests and not_object:
            update_requests = [format_mongo_object(
                record) for record in update_requests]

        return {
            "update_requests": update_requests,
            "pagination": {
                "count": len(update_requests),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }

    @staticmethod
    def update(record, data):
        record = UpdateCreditRequestModel.objects(**record).modify(**data)
        NotifyTransaction.notify(record.reload())
        return record.reload()


class CreditLinesHistoricalModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = CreditLinesHistoricalModel(**data)
        record.save()
        return record


class PrepaidsModel(BaseDocument, Document):
    uuid = StringField()
    disbursement_id = StringField()
    items = DictField(required=False)

    @staticmethod
    def save_record(data):
        record = PrepaidsModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query, date=None):
        prepaid = PrepaidsModel.objects(**query).first()
        return json.loads(prepaid.to_json()) if prepaid else {}

    @staticmethod
    def update(query, data):
        record = PrepaidsModel.objects(**query).modify(**data)
        NotifyTransaction.notify(record.reload())
        return record.reload()

    @staticmethod
    def delete_find(query):
        record = PrepaidsModel.objects(**query).first()
        if record:
            record.delete()

        return {'msg': 'record delete'}

    @staticmethod
    def find_all():
        records = PrepaidsModel.objects.all()
        return records


class CompaniesModel(BaseDocument, Document):
    uuid = StringField()
    name = StringField()
    slug = StringField()
    description = StringField()

    @staticmethod
    def save_record(data):
        record = CompaniesModel(**data)
        record.save()
        return record

    @staticmethod
    def find(query, date=None):
        companie = CompaniesModel.objects(**query).first()
        return json.loads(companie.to_json()) if companie else {}

    @staticmethod
    def update(query, data):
        record = CompaniesModel.objects(**query).modify(**data)
        return record.reload()


class ContactsModel(BaseDocument, Document):
    uuid = StringField()
    document = StringField()
    email = StringField()
    name = StringField()
    deleted_at = DateTimeField(default=None)

    @staticmethod
    def save_record(data):
        record = ContactsModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = ContactsModel.objects.filter(**query).first()
        return format_mongo_object(record) if record else None

    @staticmethod
    def find_all():
        records = ContactsModel.objects.all()
        return records

    @staticmethod
    def update(query, data):
        record = ContactsModel.objects(**query).modify(**data)
        NotifyTransaction.notify(record)
        return record


class ExternalProducts(DynamicDocument):

    @staticmethod
    def save_record(data):
        record = ExternalProducts(**data)
        record.save()
        return record

    @staticmethod
    def find(query):
        record = ExternalProducts.objects.filter(**query)
        return record[0] if record else []

    @staticmethod
    def find_all():
        records = ExternalProducts.objects.all()
        return json.loads(records.to_json()) if records else {}

    @staticmethod
    def find_all_query(query):
        record = ExternalProducts.objects.filter(**query)
        return record if record else []

    @staticmethod
    def update(query, data):
        record = ExternalProducts.objects(**query).modify(**data)
        return record

    @staticmethod
    def update_all(query, data):
        record = ExternalProducts.objects(**query).update(**data)
        return record


class ReverseModel(BaseDocument, Document):
    reference = StringField(unique=True)
    credit_lines = ListField(required=False)
    disbursement = ListField(required=False)
    products = ListField(required=False)
    meta_info = DictField(required=False)
    disbursement_id = StringField(required=False)

    @staticmethod
    def save_record(data):
        record = ReverseModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = ReverseModel.objects.filter(**query).first()
        return format_mongo_object(record) if record else None

    @staticmethod
    def find_all():
        records = ReverseModel.objects.all()
        return records

    @staticmethod
    def update(query, data):
        record = ReverseModel.objects(**query).modify(**data)
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find_all_query(query):
        record = ReverseModel.objects.filter(**query)
        return record if record else []


class TmpData(Document):
    created = DateTimeField(default=datetime.datetime.utcnow)
    key = StringField()
    data = DictField()
    meta = {
        'indexes': [
            {'fields': ['created'], 'expireAfterSeconds': TIME_EXPIRE_TMP_DATA}
        ]
    }

    @staticmethod
    def save_record(data):
        record = TmpData(**data)
        record.save()
        return record

    @staticmethod
    def delete(query):
        record = TmpData.objects(**query)
        if record:
            record.delete()

    @staticmethod
    def find(query):
        record = TmpData.objects.filter(**query).first()
        return format_mongo_object(record).get("data") if record else []


class TmpDataLinesPublish(Document):
    created = DateTimeField(default=datetime.datetime.utcnow)
    key = StringField()
    data = StringField()
    meta = {
        'indexes': [
            {'fields': ['created'], 'expireAfterSeconds': TIME_EXPIRE_TMP_DATA}
        ]
    }

    @staticmethod
    def save_record(data):
        record = TmpDataLinesPublish(**data)
        record.save()
        return record


class CreditLinesArrearModel(Document):
    created = DateTimeField(default=datetime.datetime.utcnow)
    date_calculate = DateTimeField()
    credit_line_id = StringField()
    status = StringField()
    retries = IntField(default=0)
    error = StringField(default="")
    error_date = DateTimeField()
    published = BooleanField(default=False)
    data_to_publish = DictField(default={})

    meta = {
        'indexes': [
            {'fields': ['created'],
                'expireAfterSeconds': TIME_EXPIRE_TMP_DATA_CREDIT_LINES}
        ]
    }

    @staticmethod
    def save_record(data):
        record = CreditLinesArrearModel(**data)
        record.save()
        return record

    @staticmethod
    def find(query):
        record = CreditLinesArrearModel.objects.filter(**query).all()
        return [format_mongo_object(line) for line in record]

    @staticmethod
    def update(query, data):
        record = CreditLinesArrearModel.objects(**query).modify(**data)
        return record


class Payments(BaseDocument, Document):
    uuid = StringField()
    payment_request_id = IntField()
    disbursement_id = StringField()
    date_at = DateTimeField()
    original_amount = FloatField()
    applied_amount = FloatField()
    capital = FloatField()
    total_charges = FloatField()
    debt_left = StringField()
    meta_charges = StringField()
    meta_calculate = StringField()
    created_by = DateTimeField()
    updated_by = DateTimeField()
    deleted_by = DateTimeField()

    @staticmethod
    def find(to_date, query):
        query['deleted_at'] = None
        query['date_at__lte'] = to_date
        payments = Payments.objects.filter(**query)

        return [format_mongo_object(pay) for pay in payments]

    @staticmethod
    def find_first(query):
        query['deleted_at'] = None

        payment = Payments.objects.filter(**query).all()
        return format_mongo_object(payment[0]) if payment else None

    @staticmethod
    def find_payments_by_disbursements_ids(params) -> dict:
        # Get default params -------------------------------------------------
        page_number = int(params.get("params", {}).get("pageNumber", 1))
        date_paid = params.get("params", {}).get("paid_at", [])
        paid_at = get_date_from_str(
            date_paid) if isinstance(date_paid, str) else date_paid
        per_page = int(params.get("params", {}).get("perPage", 15))
        disbursements_ids = params.get("disbursements_ids", [])
        offset = (page_number - 1) * per_page

        # format and validate date --------------------------------------------
        date_from = (
            paid_at[0] if len(paid_at) > 0 and validate_date(
                paid_at[0]) else None
        )
        date_to = (
            paid_at[1] if len(paid_at) > 1 and validate_date(
                paid_at[1]) else get_now()
        )

        # Build query ---------------------------------------------------------
        query = {}
        if date_from:
            query = {
                'disbursement_id__in': disbursements_ids,
                'date_at__gte': date_from,
                'date_at__lte': date_to,
                'deleted_at': None
            }
        else:
            query = {
                'disbursement_id__in': disbursements_ids,
                'deleted_at': None
            }

        payments = Payments.objects.filter(
            **query).skip(offset).limit(per_page)

        count = Payments.objects(**query).count()

        return {
            "payments": [format_mongo_object(pay) for pay in payments],
            "total_record": len(payments),
            "total_pages": math.ceil(count / per_page),
            "per_page": per_page,
            "page_number": page_number,
        }

    @staticmethod
    def find_all(query, order=None, format=False):
        query['deleted_at'] = None
        query['updated_at__ne'] = None
        sub_query = Payments.objects.filter(**query)

        if order:
            sub_query = Payments.objects.filter(
                **query).order_by('-date_at')

        payments = sub_query.all()

        if format:
            return payments

        return [format_mongo_object(pay) for pay in payments]

    @staticmethod
    def get_meta(path):
        bucket = AWS['payment_bucket']
        data = S3ServiceProvider.get(path, bucket)
        return data

    @staticmethod
    def save_meta(query, column, data):
        query['deleted_at'] = None
        record = Payments.objects.filter(**query).first()
        file_path = (
            f'payment_request/{column}/{meta_date()}/{record.sign}.json')
        bucket = AWS['payment_bucket']
        S3ServiceProvider.put(data, file_path, bucket)
        data = {}
        data["updated_at"] = get_now()
        data[column] = file_path
        record = Payments.objects(**query).modify(**data)
        return record.reload()

    @staticmethod
    def update(query, data):
        query['deleted_at'] = None
        record = Payments.objects.filter(**query).first()
        data["updated_at"] = get_now()
        for key, value in data.items():
            setattr(record, key, value)
        NotifyTransaction.notify(record)
        Payments.objects(**query).modify(**data)

        return record

    @staticmethod
    def delete(query):
        data = {}
        data["deleted_at"] = get_now()
        record = Payments.objects(**query).modify(**data)

        for key, value in data.items():
            setattr(record, key, value)

        return record

    @staticmethod
    def filter_records(query, fields_to_get, order):
        query['deleted_at'] = None
        sub_query = Payments.objects(**query) \
            .only(*fields_to_get)

        if order:
            sub_query = sub_query \
                .order_by('-created_at') \

        sub_query.all()

        result = (
            [format_mongo_object(data, fields_to_get) for data in sub_query]
            if fields_to_get
            else [format_mongo_object(data) for data in sub_query]
        )

        return result

    @staticmethod
    def get_duplicate_payments():
        match = "$match"
        result = Payments._get_collection().aggregate([
            {match: {
                'deleted_at': None
            }},
            {'$group': {
                '_id': {'payment_request_id': '$payment_request_id',
                        'disbursement_id': '$disbursement_id'},
                'count_payments': {'$sum': 1}
            }},
            {match: {
                'count_payments': {'$gt': 1}
            }},
        ])

        return [dict(pay['_id']) for pay in result] if result else []


class PaymentRequest(BaseDocument, Document):
    uuid = StringField()
    credit_line_id = StringField()
    sign = StringField()
    date_to_calculate = DateTimeField()
    freezed_on = DateTimeField()
    sign = StringField()
    amount = FloatField()
    reference = StringField()
    amount_applied = FloatField()
    disbursement_id = StringField()
    contact_id = StringField()
    payment_id = IntField()
    payment_method_id = IntField()
    user_id = IntField()
    is_debit = IntField()
    meta_request = StringField()
    meta_calculator = StringField()
    application_amount = StringField()
    is_calculated = IntField()
    processed_at = DateTimeField()
    created_at = DateTimeField()
    updated_at = DateTimeField()
    deleted_at = DateTimeField(default=None)

    @staticmethod
    def find(query, get_obj=None):
        query['deleted_at'] = None
        payment_request = PaymentRequest.objects.filter(**query).first()

        if get_obj:
            return payment_request
        return format_mongo_object(payment_request) if payment_request else None

    @staticmethod
    def find_all_by_query(query):
        payment_request = PaymentRequest.objects.filter(**query)
        return json.loads(payment_request.to_json()) if payment_request else {}

    @staticmethod
    def save_meta(query, column, data):
        query['deleted_at'] = None
        record = PaymentRequest.objects.filter(**query).first()
        file_path = (
            f'payment_request/{column}/{meta_date()}/{record.sign}.json')
        bucket = AWS['payment_bucket']
        S3ServiceProvider.put(data, file_path, bucket)
        data = {}
        data["updated_at"] = get_now()
        data[column] = file_path

        record = PaymentRequest.objects(**query).modify(**data)

        return record.reload()

    @staticmethod
    def get_meta(query, column):
        record = PaymentRequest.objects.filter(**query).first()
        file_path = getattr(record, column)
        bucket = AWS['payment_bucket']
        data = S3ServiceProvider.get(file_path, bucket)
        return data

    @staticmethod
    def save_record(data):
        data["created_at"] = get_now()
        record = PaymentRequest(**data)
        record.save()
        return format_mongo_object(record) if record else None

    @staticmethod
    def find_all_by_query_date(query):
        date_from = query.get("date_from", None)
        date_to = query.get("date_to", None)
        payment_requests = PaymentRequest.objects.filter(**{
            "updated_at__gte": date_from,
            "updated_at__lte": date_to,
            "deleted_at": None
        })
        return json.loads(payment_requests.to_json()) if payment_requests else {}

    @staticmethod
    def update(query, data):
        query['deleted_at'] = None
        data['updated_at'] = get_now()
        record = PaymentRequest.objects(**query).modify(**data)
        return record.reload() if record else {}

    @staticmethod
    def delete(query):
        record = PaymentRequest.objects(**query).modify(**{
            "deleted_at": get_now()
        })
        return record.reload() if record else {}

    @staticmethod
    def get_unprocessed_payments():
        first = '$first'
        record = PaymentRequest._get_collection().aggregate(
            [
                {'$match': {
                    "processed_at": None,
                    "deleted_at": None,
                    "credit_line_id__ne": None, }
                 },
                {'$group': {
                    '_id': '$credit_line_id',
                    'id': {first: '$_id'},
                    'credit_line_id': {first: '$credit_line_id'},
                    'date_to_calculate': {first: '$date_to_calculate'}, }
                 },
                {
                    '$sort': {
                        'date_to_calculate': 1
                    }
                }
            ])

        return [dict(pay) for pay in record] if record else []


class PaymentMethods(BaseDocument, Document):
    uuid = StringField()
    name = StringField()
    banks_id = IntField()
    payment_type_id = IntField()
    created_at = DateTimeField()
    updated_at = DateTimeField()
    deleted_at = DateTimeField()

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = PaymentMethods.objects.filter(**query).first()
        return format_mongo_object(record) if record else None

    @staticmethod
    def return_all_data():
        payment_methods = PaymentMethods.objects().all()
        return json.loads(payment_methods.to_json()) if payment_methods else {}


class PaymentReturns(BaseDocument, Document):
    amount = FloatField()
    description = StringField()
    payment_request_id = IntField()
    incoming_bank = IntField()
    outbound_bank_id = IntField()
    refundable = IntField()
    refunded_at = DateTimeField()
    refunded_by = IntField()
    created_by = IntField()
    created_at = DateTimeField()
    updated_at = DateTimeField()

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        payment_returns = PaymentReturns.objects.filter(**query).first()

        return format_mongo_object(payment_returns)

    @staticmethod
    def update(query, data):
        query['deleted_at'] = None
        data["updated_at"] = get_now()
        record = PaymentReturns.objects(**query).modify(**data)

        for key, value in data.items():
            setattr(record, key, value)

        return record

    @staticmethod
    def find_all(query, not_order=None):
        query['deleted_at'] = None
        payments_return = PaymentReturns.objects.filter(
            **query).order_by('-created_at')

        if not_order:
            payments_return = PaymentReturns.objects.filter(**query).all()

        return [format_mongo_object(pay) for pay in payments_return]


class PaymentTypes(BaseDocument, Document):
    uuid = StringField()
    name = StringField()
    deleted_by = DateTimeField()
    created_by = DateTimeField()
    updated_by = DateTimeField()

    @staticmethod
    def find(query=None):
        query = query if query else {}
        query['deleted_at'] = None
        pay_type = PaymentTypes.objects.filter(**query).first()

        return format_mongo_object(pay_type)


class TemplateModel(BaseDocument, Document):
    name = StringField(unique=True)
    data = DictField(required=True)

    @staticmethod
    def save_record(data):
        record = TemplateModel(**data)
        record.save()
        return format_mongo_object(record) if record else None

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = TemplateModel.objects.filter(**query).first()
        return format_mongo_object(record) if record else []

    @staticmethod
    def find_all():
        records = TemplateModel.objects.all()
        return [format_mongo_object(record) for record in records]

    @staticmethod
    def update(query, data):
        record = TemplateModel.objects(**query).modify(**data)
        NotifyTransaction.notify(record)
        return record.reload()


class StorePreviusData(Document):
    created = DateTimeField(default=datetime.datetime.utcnow)
    key = StringField()
    data = DictField(required=False)
    deleted_at = DateTimeField(default=None)
    meta = {
        'indexes': [
            {'fields':
             ['created'], 'expireAfterSeconds': TIME_EXPIRE_STORE_PREVIUS_DATA}
        ]
    }

    @staticmethod
    def save_record(data):
        record = StorePreviusData(**data)
        record.save()
        return record

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = StorePreviusData.objects.filter(**query).first()
        return format_mongo_object(record) if record else []


class ReleaseCapital(Document):
    created = DateTimeField(default=datetime.datetime.utcnow)
    credit_line_id = StringField()
    status = StringField()
    error = StringField(default="")

    meta = {
        'indexes': [
            {'fields': ['created'], 'expireAfterSeconds': TIME_EXPIRE_TMP_DATA}
        ]
    }

    @staticmethod
    def save_record(data):
        record = ReleaseCapital(**data)
        record.save()
        return record

    @staticmethod
    def find(query):
        record = ReleaseCapital.objects.filter(**query).first()
        return record

    @staticmethod
    def find_all(query):
        record = ReleaseCapital.objects.filter(**query)
        return record if record else []

    @staticmethod
    def update(query, data):
        record = ReleaseCapital.objects(**query).modify(**data)
        return record


class TrackingModel(BaseDocument, Document):
    email = EmailField()
    service_desk = StringField()

    @staticmethod
    def save_record(data):
        record = TrackingModel(**data)
        record.save()
        return record


class ClientCloseToArrear(Document):
    created_at = DateTimeField(default=datetime.datetime.utcnow)
    list_date = DateTimeField()
    document = StringField()
    full_name = StringField()
    phone = StringField()
    email = StringField()
    date_disbursed = DateTimeField()
    disbursement_amount = FloatField()
    credit_line = StringField()
    days_left_to_expire = IntField()
    due_date_quota = DateTimeField()
    value_due_quota = FloatField()
    number_quota_late = IntField()
    total_quotas = IntField()
    debt_to_date = FloatField()
    meta = {
        'indexes': [
            {'fields': ['created_at'],
                'expireAfterSeconds': TIME_EXPIRE_TMP_DATA_CREDIT_LINES}
        ]
    }

    @staticmethod
    def save_record(data):
        record = ClientCloseToArrear(**data)
        record.save()
        return record

    @staticmethod
    def find(query):
        record = ClientCloseToArrear.objects.filter(**query).all()
        return [format_mongo_object(line) for line in record]

    @staticmethod
    def update(query, data):
        record = ClientCloseToArrear.objects(**query).modify(**data)
        return record
