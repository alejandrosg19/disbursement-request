from sqlalchemy import Column, Integer
from sqlalchemy.orm import load_only
from config import Session, Base, engine


def as_dict(model_instance, array_fields={}):
    if model_instance is None:
        return
    return {c: str(getattr(model_instance, c))
            for c in (model_instance.__table__.columns.keys()
            if array_fields == {} else array_fields)}


class Contacts(Base):
    __tablename__ = 'contacts'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)

    @staticmethod
    def find(query={}):
        session = Session()
        query['deleted_at'] = None
        contact = session.query(Contacts).filter_by(**query).first()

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
        uids = session.query(CreditLines) \
            .options(load_only(*fields_to_get)) \
            .filter_by(**query) \
            .limit(5)  # all()
        return [as_dict(uid, fields_to_get) for uid in uids]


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
    def find(date, query):
        session = Session()
        query['deleted_at'] = None
        payments = session.query(Payments) \
            .filter_by(**query) \
            .filter(Payments.date_at <= date) \
            .all()

        return [as_dict(pay) for pay in payments]


# This line is mandatory, it is to avoid writing the columns names for
# each table
# Google it sqlalchemy automap
Base.prepare(engine, reflect=True)
