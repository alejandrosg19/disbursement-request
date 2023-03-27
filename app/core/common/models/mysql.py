from config.settings import AWS
from sqlalchemy import Column, Integer
from sqlalchemy import desc
from sqlalchemy.orm import load_only
from app.core.common.utils import (
    as_dict,
    validate_date,
    get_date_from_str,
    get_now,
    meta_date
)
from sqlalchemy_paginator import Paginator
from config import Session, Base, engine
from app.core.common.infraestructure.s3_service_provider import (
    S3ServiceProvider
)
from app.core.common.transaction_notifications import (
    NotifyTransaction
)


class Contacts(Base):
    __tablename__ = 'contacts'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(query=None):
        query = query if query else {}

        session = Session()
        query['deleted_at'] = None
        contact = session.query(Contacts).filter_by(**query).first()
        session.close()

        return as_dict(contact)


class Applications(Base):
    __tablename__ = 'applications'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)


class ApplicationHistories(Base):
    __tablename__ = 'application_histories'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)


class CreditLines(Base):
    __tablename__ = 'credit_lines'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def filter_records(query, fields_to_get):
        session = Session()
        query['deleted_at'] = None
        uids = session.query(CreditLines) \
            .options(load_only(*fields_to_get)) \
            .filter_by(**query) \
            .all()
        session.close()
        return [as_dict(uid, fields_to_get) for uid in uids]

    @staticmethod
    def find(query=None, no_deleted=False):
        query = query if query else {}

        session = Session()
        if no_deleted:
            query['deleted_at'] = None
        contact = session.query(CreditLines).filter_by(**query).first()
        session.close()

        return as_dict(contact)


class CreditLineHistories(Base):
    __tablename__ = 'credit_line_histories'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)


class ApplicationQuotas(Base):
    __tablename__ = 'application_quotas'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)


class Payments(Base):
    __tablename__ = 'payments'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(to_date, query,
             get_payment_delete=False):
        session = Session()
        if not get_payment_delete:
            query['deleted_at'] = None

        payments = session.query(Payments) \
            .filter_by(**query) \
            .filter(Payments.date_at <= to_date) \
            .all()
        session.close()

        return [as_dict(pay) for pay in payments]

    @staticmethod
    def find_first(query):
        session = Session()
        query['deleted_at'] = None
        payment = session.query(Payments) \
            .filter_by(**query) \
            .all()
        session.close()

        return as_dict(payment[0]) if payment else None

    @staticmethod
    def find_payments_by_disbursements_ids(params) -> dict:
        # Get default params -------------------------------------------------
        page_number = int(params.get("params", {}).get("pageNumber", 1))
        date_paid = params.get("params", {}).get("paid_at", [])
        paid_at = get_date_from_str(
            date_paid) if type(date_paid) == str else date_paid
        per_page = int(params.get("params", {}).get("perPage", 15))
        disbursements_ids = params.get("disbursements_ids", [])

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
        session = Session()
        if date_from:
            query = session.query(Payments).filter(
                Payments.disbursement_id.in_(disbursements_ids),
                Payments.date_at >= date_from,
                Payments.date_at <= date_to,
                Payments.deleted_at.is_(None)
            ).order_by(desc(Payments.created_at))
        else:
            query = session.query(Payments).filter(
                Payments.disbursement_id.in_(disbursements_ids),
                Payments.deleted_at.is_(None)
            ).order_by(desc(Payments.created_at))

        payments = []
        total_record = 0
        total_pages = 1

        try:
            paginator_info = Paginator(query_set=query,
                                       per_page_limit=per_page
                                       ).page(page_number)

            payments = paginator_info.object_list
            total_record = paginator_info.paginator.count
            total_pages = paginator_info.paginator.total_pages
        except TypeError:
            pass

        session.close()

        return {
            "payments": [as_dict(pay) for pay in payments],
            "total_record": total_record,
            "total_pages": total_pages,
            "per_page": per_page,
            "page_number": page_number,
        }

    @staticmethod
    def find_all(query, order=None, format=False):
        query['deleted_at'] = None
        session = Session()
        sub_query = session.query(Payments) \
            .filter_by(**query) \
            .filter(Payments.updated_at.isnot(None))

        if order:
            sub_query = sub_query \
                .order_by(desc(Payments.date_at))

        payments = sub_query.all()

        session.close()
        if format:
            return payments
        return [as_dict(pay) for pay in payments]

    @staticmethod
    def get_meta(path):
        bucket = AWS['payment_bucket']
        data = S3ServiceProvider.get(path, bucket)
        return data

    @staticmethod
    def save_meta(query, column, data):
        query['deleted_at'] = None
        session = Session()
        record = session.query(Payments).filter_by(**query).first()
        file_path = f'payments/{column}/{meta_date()}/{record.uuid}.json'
        bucket = AWS['payment_bucket']
        S3ServiceProvider.put(data, file_path, bucket)
        data = {}
        data["updated_at"] = get_now()
        data[column] = file_path
        for key, value in data.items():
            setattr(record, key, value)
        session.commit()
        session.close()

        return record

    @staticmethod
    def update(query, data):
        session = Session()
        query['deleted_at'] = None
        record = session.query(Payments).filter_by(**query).first()
        data["updated_at"] = get_now()
        for key, value in data.items():
            setattr(record, key, value)
        NotifyTransaction.notify(record)
        session.commit()
        session.close()
        return record

    @staticmethod
    def delete(query):
        session = Session()
        record = session.query(
            Payments).filter_by(**query).first()

        data = {}
        data["deleted_at"] = get_now()
        for key, value in data.items():
            setattr(record, key, value)
        session.commit()
        session.close()
        return record

    @staticmethod
    def filter_records(query, fields_to_get, order):
        session = Session()
        query['deleted_at'] = None
        sub_query = session.query(Payments) \
            .options(load_only(*fields_to_get)) \
            .filter_by(**query)

        if order:
            sub_query = sub_query \
                .order_by(Payments.created_at) \

        sub_query.all()
        session.close()

        result = (
            [as_dict(data, fields_to_get) for data in sub_query]
            if fields_to_get
            else [as_dict(data) for data in sub_query]
        )

        return result

    @staticmethod
    def get_duplicate_payments():
        query = """
        SELECT p.disbursement_id,
            p.payment_request_id
        FROM   payments p
        WHERE  p.deleted_at IS NULL
        GROUP  BY p.payment_request_id,
                p.disbursement_id
        HAVING Count(*) > 1;
        """
        session = Session()
        result = session.execute(query)
        session.close()

        return [dict(r.items()) for r in result] if result else []


class PaymentRequest(Base):
    __tablename__ = 'payment_requests'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(query, get_obj=None):
        session = Session()
        query['deleted_at'] = None
        payment_request = session.query(
            PaymentRequest).filter_by(**query).first()

        if get_obj:
            return payment_request

        session.close()

        return as_dict(payment_request) if payment_request else {}

    @staticmethod
    def find_by_query(query, get_obj=None):
        session = Session()
        payment_request = session.query(
            PaymentRequest).filter_by(**query).first()

        if get_obj:
            return payment_request

        session.close()

        return as_dict(payment_request) if payment_request else {}

    @staticmethod
    def find_all_by_query(query):
        session = Session()
        payment_request = session.query(
            PaymentRequest).filter_by(**query).all()

        return payment_request

    @staticmethod
    def save_meta(query, column, data):
        query['deleted_at'] = None
        session = Session()
        record = session.query(PaymentRequest).filter_by(**query).first()
        file_path = (
            f'payment_request/{column}/{meta_date()}/{record.sign}.json')
        bucket = AWS['payment_bucket']
        S3ServiceProvider.put(data, file_path, bucket)
        data = {}
        data["updated_at"] = get_now()
        data[column] = file_path
        for key, value in data.items():
            setattr(record, key, value)
        session.commit()
        session.close()

        return record

    @staticmethod
    def get_meta(query, column):
        session = Session()
        record = session.query(PaymentRequest).filter_by(**query).first()
        session.close()

        file_path = getattr(record, column)
        bucket = AWS['payment_bucket']
        data = S3ServiceProvider.get(file_path, bucket)
        return data

    @staticmethod
    def save_record(data) -> dict:
        data["created_at"] = get_now()
        payment_request = PaymentRequest(**data)

        session = Session()
        session.add(payment_request)
        session.commit()
        record = session.query(PaymentRequest).filter_by(**data).first()
        session.close()

        return as_dict(record) if record else {}

    @staticmethod
    def find_all_by_query_date(query):
        date_from = query.get("date_from", None)
        date_to = query.get("date_to", None)
        session = Session()
        payments_request = session.query(PaymentRequest).filter(
            PaymentRequest.updated_at >= date_from,
            PaymentRequest.updated_at <= date_to,
            PaymentRequest.deleted_at.is_(None)
        ).all()
        session.close()
        return payments_request

    @staticmethod
    def update(query, data):
        session = Session()
        query['deleted_at'] = None
        record = session.query(
            PaymentRequest).filter_by(**query).first()
        data["updated_at"] = get_now()
        for key, value in data.items():
            setattr(record, key, value)
        session.commit()
        session.close()
        return record

    @staticmethod
    def delete(query):
        session = Session()
        record = session.query(
            PaymentRequest).filter_by(**query).first()

        data = {}
        data["deleted_at"] = get_now()
        for key, value in data.items():
            setattr(record, key, value)
        session.commit()
        session.close()
        return record

    @staticmethod
    def get_unprocessed_payments():
        query = """
        select * from (
            select * from payment_requests as pay
            where processed_at is null and deleted_at is null
            and credit_line_id is not null
            group by pay.credit_line_id, LOWER(pay.date_to_calculate)
        ) pay_req GROUP by pay_req.credit_line_id;
        """
        session = Session()
        result = session.execute(query)
        session.close()

        return [dict(r.items()) for r in result] if result else []


class PaymentMethods(Base):
    __tablename__ = 'payment_methods'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(query):
        session = Session()
        payment_methods = session.query(
            PaymentMethods).filter_by(**query).first()

        session.close()

        return as_dict(payment_methods)

    @staticmethod
    def return_all_data():
        session = Session()

        query = {"deleted_at": None}
        payment_methods = session.query(PaymentMethods).filter_by(**query).all()

        session.close()

        list_payment_methods = [as_dict(payment_method)
                                for payment_method in payment_methods]

        return list_payment_methods


class PaymentReturns(Base):
    __tablename__ = 'payment_returns'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(query):
        session = Session()
        query['deleted_at'] = None
        payment_returns = session.query(
            PaymentReturns).filter_by(**query).first()

        session.close()

        return as_dict(payment_returns)

    @staticmethod
    def update(query, data):
        session = Session()
        query['deleted_at'] = None
        record = session.query(
            PaymentReturns).filter_by(**query).first()
        data["updated_at"] = get_now()

        for key, value in data.items():
            setattr(record, key, value)

        session.commit()
        session.close()
        return record

    @staticmethod
    def find_all(query, not_order=None):
        session = Session()
        query['deleted_at'] = None
        payments_return = session.query(PaymentReturns).filter_by(
            **query).order_by(desc(PaymentReturns.created_at)).all()

        if not_order:
            payments_return = session.query(
                PaymentReturns).filter_by(**query).all()

        session.close()
        return [as_dict(pay) for pay in payments_return]


class ApplicationFreezes(Base):
    __tablename__ = 'application_freezes'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def validate_exists(query, date) -> dict:
        session = Session()
        application_freezes = session.query(
            ApplicationFreezes).filter_by(**query)\
            .filter(ApplicationFreezes.frozen_until >= date).first()

        session.close()

        return as_dict(application_freezes) if application_freezes else {}


class Prepaids(Base):
    __tablename__ = 'prepaids'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(query, date=None) -> dict:
        date = date if date else ''

        session = Session()
        query['deleted_at'] = None
        prepaid = session.query(Prepaids).filter_by(
            **query).filter(Prepaids.created_at >= date).first()

        session.close()

        return as_dict(prepaid) if prepaid else {}

    @staticmethod
    def save(data) -> dict:
        if "items" in data:
            data["items"] = str(data["items"])

        data["created_at"] = get_now()
        prepaid = Prepaids(**data)

        session = Session()
        session.add(prepaid)
        session.commit()
        session.close()

        return prepaid

    @staticmethod
    def update(query, data) -> dict:
        if "items" in data:
            data["items"] = str(data["items"])

        data["updated_at"] = get_now()

        session = Session()
        query['deleted_at'] = None
        user_query = session.query(Prepaids).filter_by(**query).first()

        for key, value in data.items():
            setattr(user_query, key, value)

        session.commit()
        session.close()

        return user_query


class PaymentType(Base):
    __tablename__ = 'payment_types'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(query=None):
        query = query if query else {}

        session = Session()
        query['deleted_at'] = None
        pay_type = session.query(PaymentType).filter_by(**query).first()
        session.close()

        return as_dict(pay_type)


# This line is mandatory, it is to avoid writing the columns names for
# each table
# Google it sqlalchemy automap
Base.prepare(engine, reflect=True)
