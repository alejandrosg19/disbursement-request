# from datetime import date, datetime
# from decimal import Decimal
# from json import dumps
# from os import environ

# from unittest import TestCase
# from unittest.mock import patch
# import pytest
# from sqlalchemy import create_engine
# from sqlalchemy.event import listens_for


# from config import Base, Session
# from app.core.common.models.mysql import PaymentRequest
# from app.core.common.infraestructure.queryset import (
#     PaymentMethodsSqlQuerySet,
#     PaymentRequestSqlQuerySet,
# )


# FILE_PATH_1 = "filepath/1"
# FILE_PATH_2 = "filepath/2"
# FILE_PATH_3 = "filepath/3"
# FILE_PATH_4 = "filepath/4"
# FILE_PATH_DELETE = "filepath/todelete"
# SAMPLE_DATE_1 = "2022-01-02 00:00:00"
# SAMPLE_DATE_2 = "2022-01-01 00:00:00"
# SAMPLE_DATE_3 = "2022-01-05 00:00:00"


# def resolve_models_path(resource: str) -> str:
#     return f'app.core.common.models.{resource}'


# class DatabaseContent():

#     current_session = None

#     def set_database_content(self, conn):
#         # Add banks
#         query = """
#             INSERT INTO `banks` (
#                 `id`,
#                 `uuid`,
#                 `slug`,
#                 `name`,
#                 `account_number`,
#                 `available_transfer`,
#                 `available_deposit`,
#                 `available_debit`
#             )
#             VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
#         """
#         data = [
#             (1, "uuid", "slug", "name", "account_number", 1, 1, 1)
#         ]
#         conn.execute(query, data)

#         # Add Payment types
#         query = """
#             INSERT INTO `payment_types` (
#                 `id`,
#                 `uuid`,
#                 `name`
#             )
#             VALUES (%s, %s, %s)
#         """
#         data = [
#             (1, "uuid", "name")
#         ]
#         conn.execute(query, data)

#         # Add payment method
#         query = """
#             INSERT INTO `payment_methods` (
#                 `id`,
#                 `name`,
#                 `uuid`,
#                 `banks_id`,
#                 `payment_type_id`,
#                 `deleted_at`
#             ) VALUES (%s, %s, %s, %s, %s, %s)
#         """
#         data = [
#             (1, "name", "uuid-payment-method", 1, 1, None),
#             (2, "other", "other-uuid-payment-method", 1, 1, datetime(2022, 1, 2)),
#         ]
#         conn.execute(query, data)

#         # Add payment requests
#         query = """
#             INSERT INTO `payment_requests` (
#                 `id`,
#                 `uuid`,
#                 `sign`,
#                 `date_to_calculate`,
#                 `amount`,
#                 `contact_id`,
#                 `payment_method_id`,
#                 `user_id`,
#                 `is_debit`,
#                 `meta_request`,
#                 `meta_calculator`,
#                 `is_calculated`,
#                 `deleted_at`,
#                 `credit_line_id`,
#                 `updated_at`
#             ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
#         """
#         data = [
#             (1, "uuid1", "sign1", datetime(2022, 1, 1), 10000,
#                 1, 1, 1, 1, FILE_PATH_1, FILE_PATH_1, 1, None, None, datetime(2022, 1, 1)),
#             (2, "uuid2", "sign2", datetime(2022, 1, 2), 20000,
#                 1, 1, 1, 1, FILE_PATH_2, FILE_PATH_2, 1, datetime(2022, 1, 2), None, None),
#             (3, "uuid3", "sign3", datetime(2022, 1, 3), 30000,
#                 1, 1, 1, 1, FILE_PATH_3, FILE_PATH_3, 1, None, "12345", datetime(2022, 1, 3)),
#             (4, "uuidtodelete", "signtodelete", datetime(2022, 1, 4), 400000,
#                 1, 1, 1, 1, FILE_PATH_DELETE, FILE_PATH_DELETE, 1, None, "12345", None)
#         ]
#         conn.execute(query, data)

#         # Add payment returns
#         query = """
#             INSERT INTO `payment_returns` (
#                 `id`,
#                 `amount`,
#                 `description`,
#                 `payment_request_id`,
#                 `refundable`,
#                 `created_at`
#             ) VALUES (%s, %s, %s, %s, %s, %s)
#         """
#         data = [
#             (1, 1000, "description1", 1, 1, datetime(2022, 1, 1)),
#             (2, 2000, "description2", 2, 0, datetime(2022, 2, 2)),
#             (3, 3000, "description3", 3, 1, datetime(2022, 3, 3))
#         ]
#         conn.execute(query, data)

#         # Add payments
#         query = """
#             INSERT INTO `payments` (
#                 `id`,
#                 `uuid`,
#                 `date_at`,
#                 `original_amount`,
#                 `applied_amount`,
#                 `capital`,
#                 `total_charges`,
#                 `deleted_at`,
#                 `updated_at`,
#                 `disbursement_id`
#             ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
#         """
#         data = [
#             (1, "1-uuid", datetime(2022, 1, 1), 1000, 10000,
#              10000, 10000, None, datetime(2022, 1, 1), 1),
#             (2, "2-uuid", datetime(2022, 1, 2), 2000, 20000,
#              10000, 20000, None, datetime(2022, 1, 2), 1),
#             (3, "3-uuid", datetime(2022, 1, 3), 3000, 30000, 30000, 30000, datetime(2022, 3, 3),
#                 datetime(2022, 1, 3), 2),
#             (4, "4-uuid", datetime(2022, 1, 4), 4000, 40000,
#              40000, 40000, None, datetime(2022, 1, 4), 2),
#             (5, "uuidtodelete", datetime(2022, 1, 5), 5000,
#              50000, 50000, 50000, None, datetime(2022, 1, 5), 1),
#         ]
#         conn.execute(query, data)


# database_content = DatabaseContent()


# @pytest.fixture(scope="session")
# def connection():
#     engine = create_engine(
#         environ.get("MYSQL_CONNECTION_TEST")
#     )
#     connection = engine.connect()

#     yield connection

#     connection.close()


# @pytest.fixture(scope="session")
# def setup_database(connection, request):
#     Base.metadata.bind = connection
#     Base.metadata.drop_all()
#     Base.metadata.create_all()

#     database_content.set_database_content(connection)

#     def teardown():
#         Base.metadata.drop_all()

#     request.addfinalizer(teardown)


# @pytest.fixture(autouse=True)
# def session(connection, setup_database, request):
#     """Returns a database session to be used in a test.

#     This fixture also alters the application's database
#     connection to run in a transactional fashion. This means
#     that all tests will run within a transaction, all database
#     operations will be rolled back at the end of each test,
#     and no test data will be persisted after each test.

#     `autouse=True` is used so that session is properly
#     initialized at the beginning of the test suite and
#     factories can use it automatically.
#     """
#     transaction = connection.begin()
#     current_session = Session(bind=connection)
#     current_session.begin_nested()
#     current_session.expire_on_commit = False

#     @listens_for(current_session, "after_transaction_end")
#     def restart_savepoint(db_session, transaction):
#         """Support tests with rollbacks.

#         This is required for tests that call some services that issue
#         rollbacks in try-except blocks.

#         With this event the Session always runs all operations within
#         the scope of a SAVEPOINT, which is established at the start of
#         each transaction, so that tests can also rollback the
#         “transaction” as well while still remaining in the scope of a
#         larger “transaction” that’s never committed.
#         """
#         if transaction.nested and not transaction._parent.nested:
#             current_session.begin_nested()

#     def teardown():
#         transaction.rollback()

#     request.addfinalizer(teardown)

#     database_content.current_session = current_session
#     return current_session


# @pytest.mark.usefixtures("session")
# class TestPaymentMethodsSQLQuerySet(TestCase):

#     @patch(resolve_models_path("mysql.Session"))
#     def test_find(self, mock_session):
#         # Prepare models and request
#         query = {
#             'uuid': 'uuid-payment-method'
#         }

#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected = {
#             "id": "1",
#             "name": "name",
#             "uuid": query['uuid'],
#             "banks_id": "1",
#             "payment_type_id": "1",
#             "created_at": "None",
#             "created_by": "None",
#             "deleted_at": "None",
#             "deleted_by": "None",
#             "updated_at": "None",
#             "updated_by": "None"
#         }

#         # Run
#         result = PaymentMethodsSqlQuerySet.find(query)

#         # Asserts
#         assert result == expected
#         assert type(result) == dict
#         mock_session.assert_called_once_with()

#     @patch(resolve_models_path("mysql.Session"))
#     def test_return_all_data(self, mock_session):
#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected = [
#             {
#                 "id": "1",
#                 "name": "name",
#                 "uuid": "uuid-payment-method",
#                 "banks_id": "1",
#                 "payment_type_id": "1",
#                 "created_at": "None",
#                 "created_by": "None",
#                 "deleted_at": "None",
#                 "deleted_by": "None",
#                 "updated_at": "None",
#                 "updated_by": "None"
#             },
#             {
#                 "id": "2",
#                 "name": "other",
#                 "uuid": "other-uuid-payment-method",
#                 "banks_id": "1",
#                 "payment_type_id": "1",
#                 "created_at": "None",
#                 "created_by": "None",
#                 "deleted_at": SAMPLE_DATE_1,
#                 "deleted_by": "None",
#                 "updated_at": "None",
#                 "updated_by": "None"
#             }
#         ]

#         # Run
#         result = PaymentMethodsSqlQuerySet.return_all_data()

#         # Asserts
#         assert result == expected
#         assert type(result) == list
#         mock_session.assert_called_once_with()


# @pytest.mark.usefixtures("session")
# class TestPaymentRequestSqlQuerySet(TestCase):

#     @patch(resolve_models_path("mysql.Session"))
#     def test_find_obj(self, mock_session):
#         # Prepare models and request
#         query = {
#             'uuid': 'uuid1'
#         }
#         as_obj = True

#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected_attrs = {
#             "id": 1,
#             "uuid": "uuid1",
#             "sign": "sign1",
#             "date_to_calculate": date(2022, 1, 1),
#             "amount": Decimal('10000.0000000000'),
#             "contact_id": "1",
#             "payment_method_id": 1,
#             "user_id": 1,
#             "is_debit": 1,
#             "meta_request": FILE_PATH_1,
#             "meta_calculator": FILE_PATH_1,
#             "is_calculated": 1,
#             "deleted_at": None
#         }

#         # Run
#         result = PaymentRequestSqlQuerySet.find(query, as_obj)

#         # Asserts
#         assert type(result) == PaymentRequest
#         for key in expected_attrs.keys():
#             assert getattr(result, key) == expected_attrs[key]
#         mock_session.assert_called_once_with()

#     @patch(resolve_models_path("mysql.Session"))
#     def test_find_no_obj(self, mock_session):
#         # Prepare models and request
#         query = {
#             'uuid': 'uuid1'
#         }
#         as_obj = False

#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected = {
#             "id": "1",
#             "uuid": "uuid1",
#             "sign": "sign1",
#             "date_to_calculate": "2022-01-01",
#             "amount": '10000.0000000000',
#             "contact_id": "1",
#             "payment_method_id": "1",
#             "user_id": "1",
#             "is_debit": "1",
#             "meta_request": FILE_PATH_1,
#             "meta_calculator": FILE_PATH_1,
#             "is_calculated": "1",
#             "deleted_at": "None",
#             'updated_at': SAMPLE_DATE_2
#         }

#         no_required_fields = {
#             'amount_applied': 'None',
#             'application_amount': 'None',
#             'created_at': 'None',
#             'credit_line_id': 'None',
#             'disbursement_id': 'None',
#             'freezed_on': 'None',
#             'payment_id': 'None',
#             'processed_at': 'None',
#             'reference': 'None',
#         }

#         expected.update(no_required_fields)

#         # Run
#         result = PaymentRequestSqlQuerySet.find(query, as_obj)

#         # Asserts
#         assert type(result) == dict
#         assert result == expected
#         mock_session.assert_called_once_with()

#     @patch(resolve_models_path("mysql.Session"))
#     def test_find_by_query_obj(self, mock_session):
#         # Prepare models and request
#         query = {
#             'uuid': 'uuid2'
#         }
#         as_obj = True

#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected_attrs = {
#             "id": 2,
#             "uuid": "uuid2",
#             "sign": "sign2",
#             "date_to_calculate": date(2022, 1, 2),
#             "amount": Decimal('20000.0000000000'),
#             "contact_id": "1",
#             "payment_method_id": 1,
#             "user_id": 1,
#             "is_debit": 1,
#             "meta_request": FILE_PATH_2,
#             "meta_calculator": FILE_PATH_2,
#             "is_calculated": 1,
#             "deleted_at": datetime(2022, 1, 2)
#         }

#         # Run
#         result = PaymentRequestSqlQuerySet.find_by_query(query, as_obj)

#         # Asserts
#         assert type(result) == PaymentRequest
#         for key in expected_attrs.keys():
#             assert getattr(result, key) == expected_attrs[key]
#         mock_session.assert_called_once_with()

#     @patch(resolve_models_path("mysql.Session"))
#     def test_find_by_query_no_obj(self, mock_session):
#         # Prepare models and request
#         query = {
#             'uuid': 'uuid2'
#         }
#         as_obj = False

#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected = {
#             "id": "2",
#             "uuid": "uuid2",
#             "sign": "sign2",
#             "date_to_calculate": "2022-01-02",
#             "amount": "20000.0000000000",
#             "contact_id": "1",
#             "payment_method_id": "1",
#             "user_id": "1",
#             "is_debit": "1",
#             "meta_request": FILE_PATH_2,
#             "meta_calculator": FILE_PATH_2,
#             "is_calculated": "1",
#             "deleted_at": SAMPLE_DATE_1
#         }

#         no_required_fields = {
#             'amount_applied': 'None',
#             'application_amount': 'None',
#             'created_at': 'None',
#             'credit_line_id': 'None',
#             'disbursement_id': 'None',
#             'freezed_on': 'None',
#             'payment_id': 'None',
#             'processed_at': 'None',
#             'reference': 'None',
#             'updated_at': 'None'
#         }

#         expected.update(no_required_fields)

#         # Run
#         result = PaymentRequestSqlQuerySet.find_by_query(query, as_obj)

#         # Asserts
#         assert type(result) == dict
#         assert result == expected
#         mock_session.assert_called_once_with()

#     @patch(resolve_models_path("mysql.AWS"), {'payment_bucket': "bucket-test"})
#     @patch(resolve_models_path("mysql.get_now"))
#     @patch(resolve_models_path("mysql.meta_date"))
#     @patch(resolve_models_path("mysql.S3ServiceProvider.put"))
#     @patch(resolve_models_path("mysql.Session"))
#     def test_save_meta(
#         self,
#         mock_session,
#         mock_put_file,
#         mock_meta_date,
#         mock_get_now
#     ):
#         # Prepare models and request
#         query = {
#             'uuid': 'uuid1'
#         }
#         column = "meta_request"  # or meta_calculator
#         data = {
#             "soy": "data",
#             "de": "prueba",
#         }

#         # Mocks
#         mock_session.return_value = database_content.current_session
#         bucket = 'bucket-test'
#         mock_meta_date.return_value = 'meta-date-test'
#         now = datetime(2022, 1, 1)
#         mock_get_now.return_value = now
#         filepath = f'payment_request/{column}/meta-date-test/sign1.json'

#         # Expected
#         expected_attrs = {
#             "id": 1,
#             "uuid": "uuid1",
#             "sign": "sign1",
#             "date_to_calculate": date(2022, 1, 1),
#             "amount": Decimal('10000.0000000000'),
#             "contact_id": "1",
#             "payment_method_id": 1,
#             "user_id": 1,
#             "is_debit": 1,
#             "meta_request": filepath,
#             "meta_calculator": FILE_PATH_1,
#             "is_calculated": 1,
#             "deleted_at": None,
#             "updated_at": now
#         }

#         # Run
#         result = PaymentRequestSqlQuerySet.save_meta(query, column, data)

#         # Asserts
#         assert type(result) == PaymentRequest
#         for key in expected_attrs.keys():
#             assert getattr(result, key) == expected_attrs[key]

#         mock_session.assert_called_once_with()
#         mock_put_file.assert_called_once_with(
#             dumps(data),
#             filepath,
#             bucket
#         )
#         mock_meta_date.assert_called_once_with()
#         mock_get_now.assert_called_once_with()

#     @patch(resolve_models_path("mysql.get_now"))
#     @patch(resolve_models_path("mysql.Session"))
#     def test_save_record(self, mock_session, mock_now):
#         # Prepare models and request
#         data = {
#             "uuid": "uuid5",
#             "sign": "sign5",
#             "date_to_calculate": datetime(2022, 1, 5),
#             "amount": "50000.0000000000",
#             "contact_id": "1",
#             "payment_method_id": 1,
#             "user_id": 1,
#             "is_debit": 1,
#             "meta_request": FILE_PATH_4,
#             "meta_calculator": FILE_PATH_4,
#             "is_calculated": 1,
#         }

#         # Mocks
#         mock_session.return_value = database_content.current_session
#         now = datetime(2022, 1, 3)
#         mock_now.return_value = now

#         # Expected
#         expected = {
#             "id": "5",
#             "uuid": "uuid5",
#             "sign": "sign5",
#             "date_to_calculate": SAMPLE_DATE_3,
#             "amount": "50000.0000000000",
#             "contact_id": "1",
#             "payment_method_id": "1",
#             "user_id": "1",
#             "is_debit": "1",
#             "meta_request": FILE_PATH_4,
#             "meta_calculator": FILE_PATH_4,
#             "is_calculated": "1",
#             'created_at': "2022-01-03 00:00:00",
#         }

#         no_required_fields = {
#             'amount_applied': 'None',
#             'application_amount': 'None',
#             'credit_line_id': 'None',
#             'disbursement_id': 'None',
#             'freezed_on': 'None',
#             'payment_id': 'None',
#             'processed_at': 'None',
#             'reference': 'None',
#             'updated_at': 'None',
#             'deleted_at': 'None'
#         }

#         expected.update(no_required_fields)

#         # Run
#         result = PaymentRequestSqlQuerySet.save_record(data)

#         # Asserts
#         assert type(result) == dict
#         assert result == expected
#         mock_session.assert_called_once_with()
#         mock_now.assert_called_once_with()

#     @patch(resolve_models_path("mysql.get_now"))
#     @patch(resolve_models_path("mysql.Session"))
#     def test_update(self, mock_session, mock_now):
#         # Prepare models and request
#         query = {
#             "uuid": "uuid3",
#         }

#         data = {
#             "amount": 350000,
#         }

#         # Mocks
#         mock_session.return_value = database_content.current_session
#         now = datetime(2022, 1, 3)
#         mock_now.return_value = now

#         # Expected
#         expected = {
#             "id": 3,
#             "uuid": "uuid3",
#             "sign": "sign3",
#             "date_to_calculate": date(2022, 1, 3),
#             "amount": 350000,
#             "contact_id": "1",
#             "payment_method_id": 1,
#             "user_id": 1,
#             "is_debit": 1,
#             "meta_request": FILE_PATH_3,
#             "meta_calculator": FILE_PATH_3,
#             "is_calculated": 1,
#             'updated_at': datetime(2022, 1, 3),
#             'credit_line_id': "12345",
#         }

#         no_required_fields = {
#             'created_at': None,
#             'amount_applied': None,
#             'application_amount': None,
#             'disbursement_id': None,
#             'freezed_on': None,
#             'payment_id': None,
#             'processed_at': None,
#             'reference': None,
#             'deleted_at': None
#         }

#         expected.update(no_required_fields)

#         # Run
#         result = PaymentRequestSqlQuerySet.update(query, data)

#         # Asserts
#         assert type(result) == PaymentRequest
#         for key in expected.keys():
#             assert getattr(result, key) == expected[key]
#         mock_session.assert_called_once_with()
#         mock_now.assert_called_once_with()

#     @patch(resolve_models_path("mysql.get_now"))
#     @patch(resolve_models_path("mysql.Session"))
#     def test_delete(self, mock_session, mock_now):
#         # Prepare models and request
#         query = {
#             "uuid": "uuidtodelete",
#         }

#         # Mocks
#         mock_session.return_value = database_content.current_session
#         now = datetime(2022, 1, 4)
#         mock_now.return_value = now

#         # Expected
#         expected = {
#             "id": 4,
#             "uuid": "uuidtodelete",
#             "sign": "signtodelete",
#             "date_to_calculate": date(2022, 1, 4),
#             "amount": Decimal("400000.0000000000"),
#             "contact_id": "1",
#             "payment_method_id": 1,
#             "user_id": 1,
#             "is_debit": 1,
#             "meta_request": FILE_PATH_DELETE,
#             "meta_calculator": FILE_PATH_DELETE,
#             "is_calculated": 1,
#             'deleted_at': datetime(2022, 1, 4),
#             'credit_line_id': "12345",
#         }

#         no_required_fields = {
#             'updated_at': None,
#             'created_at': None,
#             'amount_applied': None,
#             'application_amount': None,
#             'disbursement_id': None,
#             'freezed_on': None,
#             'payment_id': None,
#             'processed_at': None,
#             'reference': None,
#         }

#         expected.update(no_required_fields)

#         # Run
#         result = PaymentRequestSqlQuerySet.delete(query)

#         # Asserts
#         assert type(result) == PaymentRequest
#         for key in expected.keys():
#             assert getattr(result, key) == expected[key]
#         mock_session.assert_called_once_with()
#         mock_now.assert_called_once_with()

#     @patch(resolve_models_path("mysql.Session"))
#     def test_find_all_by_query(self, mock_session):
#         # Prepare models and request
#         query = {
#             "credit_line_id": "12345",
#         }

#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected = [
#             {
#                 "id": 3,
#                 "uuid": "uuid3",
#                 "sign": "sign3",
#                 "date_to_calculate": date(2022, 1, 3),
#                 "amount": Decimal('30000.0000000000'),
#                 "contact_id": '1',
#                 "payment_method_id": 1,
#                 "user_id": 1,
#                 "is_debit": 1,
#                 "meta_request": FILE_PATH_3,
#                 "meta_calculator": FILE_PATH_3,
#                 "is_calculated": 1,
#                 "deleted_at": None,
#                 "credit_line_id": "12345",
#                 "updated_at": datetime(2022, 1, 3)
#             }

#         ]

#         # Run
#         result = PaymentRequestSqlQuerySet.find_all_by_query(query)

#         # Asserts
#         assert type(result) == list
#         assert len(result) == 2
#         for key in expected[0].keys():
#             assert getattr(result[0], key) == expected[0][key]

#     @patch(resolve_models_path("mysql.Session"))
#     def test_find_all_by_query_date(self, mock_session):
#         # Prepare models and request
#         query = {
#             "date_from": datetime(2022, 1, 1),
#             "date_to": datetime(2022, 1, 3),
#         }

#         # Mocks
#         mock_session.return_value = database_content.current_session

#         # Expected
#         expected = [
#             {
#                 "id": 1,
#                 "uuid": "uuid1",
#                 "sign": "sign1",
#                 "date_to_calculate": date(2022, 1, 1),
#                 "amount": Decimal('10000.0000000000'),
#                 "contact_id": '1',
#                 "payment_method_id": 1,
#                 "user_id": 1,
#                 "is_debit": 1,
#                 "meta_request": FILE_PATH_1,
#                 "meta_calculator": FILE_PATH_1,
#                 "is_calculated": 1,
#                 "deleted_at": None,
#                 "credit_line_id": None,
#                 "updated_at": datetime(2022, 1, 1)
#             }

#         ]

#         # Run
#         result = PaymentRequestSqlQuerySet.find_all_by_query_date(query)

#         # Asserts
#         assert type(result) == list
#         assert len(result) == 2
#         for key in expected[0].keys():
#             assert getattr(result[0], key) == expected[0][key]
#         mock_session.assert_called_once_with()

""" @patch(resolve_models_path("mysql.Session"))
    def test_get_unprocessed_payments(self, mock_session):
        # Prepare models and request
        # method not query

        # Mocks
        mock_session.return_value = database_content.current_session

        # Expected
        expected = [
            {
                "id": 3,
                "uuid": "uuid3",
                "sign": "sign3",
                "date_to_calculate": date(2022, 1, 3),
                "amount": Decimal('30000.0000000000'),
                "contact_id": '1',
                "payment_method_id": 1,
                "user_id": 1,
                "is_debit": 1,
                "meta_request": FILE_PATH_3,
                "meta_calculator": FILE_PATH_3,
                "is_calculated": 1,
                "deleted_at": None,
                "credit_line_id": "12345",
                "updated_at": datetime(2022, 1, 3)
            }

        ]

        # Run
        result = PaymentRequestSqlQuerySet.get_unprocessed_payments()

        # Asserts
        assert type(result) == list
        assert len(result) == 1
        for key in expected[0].keys():
            assert result[0][key] == expected[0][key] """


""" @pytest.mark.usefixtures("session")
class TestPaymentsReturnSqlQuerySet(TestCase):

    @patch(resolve_models_path("mysql.Session"))
    def test_find(self, mock_session):
        # Prepare models and request
        query = {
            'id': 1
        }

        # Mocks
        mock_session.return_value = database_content.current_session

        # Expected
        other_fields = {
            'created_by': 'None',
            'deleted_at': 'None',
            'incoming_bank_id': 'None',
            'outbound_bank_id': 'None',
            'refunded_at': 'None',
            'refunded_by': 'None',
            'updated_at': 'None'
        }
        expected = {
            "created_at": SAMPLE_DATE_2,
            "id": "1",
            "amount": "1000.0000000000",
            "description": "description1",
            "payment_request_id": "1",
            "refundable": "1",
            **other_fields
        }

        # Run
        result = PaymentsReturnQuerySet.find(query)

        # Asserts
        assert type(result) == dict
        assert expected == result
        mock_session.assert_called_once_with()

    @patch(resolve_models_path("mysql.Session"))
    def test_find_all(self, mock_session):
        # ####### ORDERED ####### #
        # Prepare models and request
        query = {
            'refundable': 1
        }
        is_not_order = None

        # Mocks
        mock_session.return_value = database_content.current_session

        # Expected
        other_fields = {
            'created_by': 'None',
            'deleted_at': 'None',
            'incoming_bank_id': 'None',
            'outbound_bank_id': 'None',
            'refunded_at': 'None',
            'refunded_by': 'None',
            'updated_at': 'None'
        }
        expected = [
            {
                "id": "3",
                "amount": "3000.0000000000",
                "description": "description3",
                "payment_request_id": "3",
                "refundable": "1",
                "created_at": "2022-03-03 00:00:00",
                **other_fields
            },
            {
                "id": "1",
                "amount": "1000.0000000000",
                "description": "description1",
                "payment_request_id": "1",
                "refundable": "1",
                "created_at": SAMPLE_DATE_2,
                **other_fields
            },
        ]

        # Run
        result = PaymentsReturnQuerySet.find_all(query, is_not_order)

        # Asserts
        assert type(result) == list
        assert expected == result
        mock_session.assert_called_once_with()

        # ####### NOT ORDERED ####### #
        # Prepare request
        is_not_order = True
        expected.reverse()

        # Run
        result = PaymentsReturnQuerySet.find_all(query, is_not_order)

        # Asserts
        assert type(result) == list
        assert expected == result
        mock_session.assert_called_with()
        assert mock_session.call_count == 2

    @patch(resolve_models_path("mysql.get_now"))
    @patch(resolve_models_path("mysql.Session"))
    def test_update(self, mock_session, mock_now):
        # Prepare models and request
        query = {
            'id': 2,
            'description': 'description2'
        }
        data = {
            'description': 'description2.0'
        }

        # Mocks
        mock_session.return_value = database_content.current_session
        now = datetime(2022, 2, 20)
        mock_now.return_value = now

        # Expected
        other_fields = {
            'created_by': None,
            'deleted_at': None,
            'incoming_bank_id': None,
            'outbound_bank_id': None,
            'refunded_at': None,
            'refunded_by': None,
        }
        expected_attrs = {
            "id": 2,
            "amount": Decimal("2000.0000000000"),
            "description": "description2.0",
            "payment_request_id": 2,
            "refundable": 0,
            "created_at": datetime(2022, 2, 2),
            'updated_at': now,
            **other_fields
        }
        # Run
        result = PaymentsReturnQuerySet.update(query, data)

        # Asserts
        assert type(result) == PaymentReturns
        for key in expected_attrs.keys():
            assert getattr(result, key) == expected_attrs[key]
        mock_session.assert_called_once_with()

 """


""" @pytest.mark.usefixtures("session")
class TestPaymentsQuerySet(TestCase):

    @patch(resolve_models_path("mysql.Session"))
    def test_find(self, mock_session):
        # Prepare models and request
        to_date = datetime(2022, 1, 2)
        query = {
            'capital': 10000
        }

        # Mocks
        mock_session.return_value = database_content.current_session

        # Expected
        other_fields = {
            'created_by': 'None',
            'created_at': 'None',
            'debt_left': 'None',
            'deleted_at': 'None',
            'updated_by': 'None',
            'meta_calculate': 'None',
            'meta_charges': 'None',
            'deleted_by': 'None',
            'payment_request_id': 'None',
        }
        expected = [
            {
                "id": "1",
                "uuid": "1-uuid",
                "date_at": "2022-01-01",
                "original_amount": "1000.0000000000",
                "applied_amount": "10000.0000000000",
                "capital": "10000.0000000000",
                "total_charges": "10000.0000000000",
                'updated_at': SAMPLE_DATE_2,
                "disbursement_id": "1",
                **other_fields
            },
            {
                "id": "2",
                "uuid": "2-uuid",
                "date_at": "2022-01-02",
                "original_amount": "2000.0000000000",
                "applied_amount": "20000.0000000000",
                "capital": "10000.0000000000",
                "total_charges": "20000.0000000000",
                "updated_at": SAMPLE_DATE_1,
                "disbursement_id": "1",
                **other_fields
            }
        ]

        # Run
        result = PaymentsQuerySet.find(to_date, query)

        # Asserts
        assert type(result) == list
        assert result == expected
        mock_session.assert_called_once_with()

    @patch(resolve_models_path("mysql.Session"))
    def find_find_first(self, mock_session):
        # Prepare models and request
        query = {
            'id': 1
        }

        # Mocks
        mock_session.return_value = database_content.current_session

        # Expected
        other_fields = {
            'created_by': 'None',
            'created_at': 'None',
            'debt_left': 'None',
            'deleted_at': 'None',
            'updated_at': 'None',
            'disbursement_id': 'None',
            'meta_calculate': 'None',
            'meta_charges': 'None',
            'deleted_by': 'None',
            'payment_request_id': 'None',
            'updated_by': 'None'
        }
        expected = {
            "id": "1",
            "uuid": "1-uuid",
            "date_at": "2022-01-01",
            "original_amount": "1000.0000000000",
            "applied_amount": "10000.0000000000",
            "capital": "10000.0000000000",
            "total_charges": "10000.0000000000",
            **other_fields
        }

        # Run
        result = PaymentsQuerySet.find_first(query)

        # Asserts
        assert type(result) == dict
        assert result == expected
        mock_session.assert_called_once_with()

    @patch(resolve_models_path("mysql.Session"))
    def test_find_all_no_order(self, mock_session):
        # Prepare models and request
        query = {}
        is_order = False
        is_format = False

        # Mocks
        mock_session.return_value = database_content.current_session

        # Expected
        other_fields = {
            'created_by': 'None',
            'created_at': 'None',
            'debt_left': 'None',
            'deleted_at': 'None',
            'meta_calculate': 'None',
            'meta_charges': 'None',
            'deleted_by': 'None',
            'payment_request_id': 'None',
            'updated_by': 'None'
        }
        expected = [
            {
                "id": "1",
                "uuid": "1-uuid",
                "date_at": "2022-01-01",
                "original_amount": "1000.0000000000",
                "applied_amount": "10000.0000000000",
                "capital": "10000.0000000000",
                "total_charges": "10000.0000000000",
                "updated_at": SAMPLE_DATE_2,
                "disbursement_id": "1",
                **other_fields
            },
            {
                "id": "2",
                "uuid": "2-uuid",
                "date_at": "2022-01-02",
                "original_amount": "2000.0000000000",
                "applied_amount": "20000.0000000000",
                "capital": "10000.0000000000",
                "total_charges": "20000.0000000000",
                "updated_at": SAMPLE_DATE_1,
                "disbursement_id": "1",
                **other_fields
            },
            {
                "id": "4",
                "uuid": "4-uuid",
                "date_at": "2022-01-04",
                "original_amount": "4000.0000000000",
                "applied_amount": "40000.0000000000",
                "capital": "40000.0000000000",
                "total_charges": "40000.0000000000",
                "updated_at": "2022-01-04 00:00:00",
                "disbursement_id": "2",
                **other_fields
            },
            {
                "id": "5",
                "uuid": "uuidtodelete",
                "date_at": "2022-01-05",
                "original_amount": "5000.0000000000",
                "applied_amount": "50000.0000000000",
                "capital": "50000.0000000000",
                "total_charges": "50000.0000000000",
                'updated_at': SAMPLE_DATE_3,
                "disbursement_id": "1",
                **other_fields
            }
        ]

        # Run
        result = PaymentsQuerySet.find_all(query, is_order, is_format)

        # Asserts
        assert type(result) == list
        assert result == expected
        mock_session.assert_called_once_with()

    @patch(resolve_models_path("mysql.Session"))
    def test_find_all_ordered_formatted(self, mock_session):
        # Prepare models and request
        query = {}
        is_order = True
        is_format = True

        # Mocks
        mock_session.return_value = database_content.current_session

        # Expected
        expected_ids = (5, 4, 2, 1)

        # Run
        result = PaymentsQuerySet.find_all(query, is_order, is_format)

        # Asserts
        assert type(result) == list
        assert result[0].id == expected_ids[0]
        assert result[1].id == expected_ids[1]
        assert result[2].id == expected_ids[2]
        assert result[3].id == expected_ids[3]
        mock_session.assert_called_once_with()

    @patch(resolve_models_path("mysql.AWS"), {'payment_bucket': "bucket-test"})
    @patch(resolve_models_path("mysql.S3ServiceProvider.get"))
    def test_get_meta(self, mock_s3):
        # Prepare models and request
        path = "path-test"

        # Mocks
        result = "s3_file"
        mock_s3.return_value = result

        # Expected
        expected = result

        # Run
        result = PaymentsQuerySet.get_meta(path)

        # Asserts
        assert expected == result
        mock_s3.assert_called_once_with(path, "bucket-test")

    @patch(resolve_models_path("mysql.AWS"), {'payment_bucket': "bucket-test"})
    @patch(resolve_models_path("mysql.get_now"))
    @patch(resolve_models_path("mysql.meta_date"))
    @patch(resolve_models_path("mysql.S3ServiceProvider.put"))
    @patch(resolve_models_path("mysql.Session"))
    def test_save_meta(
        self,
        mock_session,
        mock_put_file,
        mock_meta_date,
        mock_get_now
    ):
        # Prepare models and request
        query = {
            'uuid': '1-uuid'
        }
        column = "meta_request"  # or meta_calculator
        data = {
            "soy": "data",
            "de": "prueba",
        }

        # Mocks
        mock_session.return_value = database_content.current_session
        bucket = 'bucket-test'
        mock_meta_date.return_value = 'meta-date-test'
        now = datetime(2022, 1, 1)
        mock_get_now.return_value = now
        filepath = f'payments/{column}/meta-date-test/1-uuid.json'

        # Expected
        other_fields = {
            'created_by': None,
            'created_at': None,
            'debt_left': None,
            'deleted_at': None,
            'meta_calculate': None,
            'meta_charges': None,
            'deleted_by': None,
            'payment_request_id': None,
            'updated_by': None
        }
        expected_attrs = {
            "id": 1,
            "uuid": "1-uuid",
            "date_at": date(2022, 1, 1),
            "original_amount": Decimal("1000.0000000000"),
            "applied_amount": Decimal("10000.0000000000"),
            "capital": Decimal("10000.0000000000"),
            "total_charges": Decimal("10000.0000000000"),
            "updated_at": datetime(2022, 1, 1),
            "disbursement_id": "1",
            **other_fields
        }

        # Run
        result = PaymentsQuerySet.save_meta(query, column, data)

        # Asserts
        assert type(result) == Payments
        for key in expected_attrs.keys():
            assert getattr(result, key) == expected_attrs[key]

        mock_session.assert_called_once_with()
        mock_put_file.assert_called_once_with(
            dumps(data),
            filepath,
            bucket
        )
        mock_meta_date.assert_called_once_with()
        mock_get_now.assert_called_once_with()

    @patch(resolve_models_path("mysql.get_now"))
    @patch(resolve_models_path("mysql.NotifyTransaction.notify"))
    @patch(resolve_models_path("mysql.Session"))
    def test_update(self, mock_session, mock_notify, mock_get_now):
        # Prepare models and request
        query = {
            'uuid': '1-uuid'
        }
        data = {
            "total_charges": 100000.2,
        }

        # Mocks
        mock_session.return_value = database_content.current_session
        now = datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Expected
        other_fields = {
            'created_by': None,
            'created_at': None,
            'debt_left': None,
            'deleted_at': None,
            'meta_calculate': None,
            'meta_charges': None,
            'deleted_by': None,
            'payment_request_id': None,
            'updated_by': None
        }
        expected_attrs = {
            "id": 1,
            "uuid": "1-uuid",
            "date_at": date(2022, 1, 1),
            "original_amount": Decimal("1000.0000000000"),
            "applied_amount": Decimal("10000.0000000000"),
            "capital": Decimal("10000.0000000000"),
            "total_charges": 100000.2000000000,
            "updated_at": now,
            "disbursement_id": "1",
            **other_fields
        }

        # Run
        result = PaymentsQuerySet.update(query, data)

        # Asserts
        assert type(result) == Payments
        for key in expected_attrs.keys():
            assert getattr(result, key) == expected_attrs[key]

        mock_session.assert_called_once_with()
        mock_notify.assert_called_once()

    @patch(resolve_models_path("mysql.get_now"))
    @patch(resolve_models_path("mysql.Session"))
    def test_delete(self, mock_session, mock_now):
        # Prepare models and request
        query = {
            "uuid": "uuidtodelete",
        }

        # Mocks
        mock_session.return_value = database_content.current_session
        now = datetime(2022, 1, 5)
        mock_now.return_value = now

        # Expected
        other_fields = {
            'created_by': None,
            'created_at': None,
            'debt_left': None,
            'meta_calculate': None,
            'meta_charges': None,
            'deleted_by': None,
            'payment_request_id': None,
            'updated_by': None
        }
        expected_attrs = {
            "disbursement_id": "1",
            "deleted_at": now,
            "id": 5,
            "uuid": "uuidtodelete",
            "date_at": date(2022, 1, 5),
            "original_amount": Decimal("5000.0000000000"),
            "applied_amount": Decimal("50000.0000000000"),
            "capital": Decimal("50000.0000000000"),
            "total_charges": Decimal("50000.0000000000"),
            "updated_at": datetime(2022, 1, 5),
            **other_fields
        }

        # Run
        result = PaymentsQuerySet.delete(query)

        # Asserts
        assert type(result) == Payments
        for key in expected_attrs.keys():
            assert getattr(result, key) == expected_attrs[key]
        mock_session.assert_called_once_with()
        mock_now.assert_called_once_with()

    @patch(resolve_models_path("mysql.get_now"))
    @patch(resolve_models_path("mysql.Session"))
    def test_find_payments_by_disbursements_ids_with_date(
        self,
        mock_session,
        mock_now
    ):
        # Prepare models and request
        params = {
            "params": {
                "pageNumber": "1",
                "paid_at": "[2022-01-02,2022-01-05]",
                "perPage": "2"
            },
            "disbursements_ids": [
                "1"
            ]
        }

        # Mocks
        mock_session.return_value = database_content.current_session
        now = datetime(2022, 1, 5)
        mock_now.return_value = now

        # Expected
        other_fields = {
            'created_by': 'None',
            'created_at': 'None',
            'debt_left': 'None',
            'deleted_at': 'None',
            'meta_calculate': 'None',
            'meta_charges': 'None',
            'deleted_by': 'None',
            'payment_request_id': 'None',
            'updated_by': 'None'
        }
        expected_payments = [
            {
                "id": "2",
                "uuid": "2-uuid",
                "date_at": "2022-01-02",
                "original_amount": "2000.0000000000",
                "applied_amount": "20000.0000000000",
                "capital": "10000.0000000000",
                "total_charges": "20000.0000000000",
                'updated_at': SAMPLE_DATE_1,
                'disbursement_id': "1",
                **other_fields
            },
            {
                "id": "5",
                "uuid": "uuidtodelete",
                "date_at": "2022-01-05",
                "original_amount": "5000.0000000000",
                "applied_amount": "50000.0000000000",
                "capital": "50000.0000000000",
                "total_charges": "50000.0000000000",
                'updated_at': SAMPLE_DATE_3,
                'disbursement_id': "1",
                **other_fields
            }
        ]

        expected = {
            "payments": expected_payments,
            "total_record": 2,
            "total_pages": 1,
            "per_page": 2,
            "page_number": 1,
        }

        # Run
        result = PaymentsQuerySet.find_payments_by_disbursements_ids(params)

        # Asserts
        assert result == expected
        mock_session.assert_called_once_with()

    @patch(resolve_models_path("mysql.get_now"))
    @patch(resolve_models_path("mysql.Session"))
    def test_find_payments_by_disbursements_ids_no_date(
        self,
        mock_session,
        mock_now
    ):
        # Prepare models and request
        params = {
            "params": {
                "pageNumber": "1",
                "perPage": "2"
            },
            "disbursements_ids": [
                "1"
            ]
        }

        # Mocks
        mock_session.return_value = database_content.current_session
        now = datetime(2022, 1, 5)
        mock_now.return_value = now

        # Expected
        other_fields = {
            'created_by': 'None',
            'created_at': 'None',
            'debt_left': 'None',
            'deleted_at': 'None',
            'meta_calculate': 'None',
            'meta_charges': 'None',
            'deleted_by': 'None',
            'payment_request_id': 'None',
            'updated_by': 'None'
        }
        expected_payments = [
            {
                "id": "1",
                "uuid": "1-uuid",
                "date_at": "2022-01-01",
                "original_amount": "1000.0000000000",
                "applied_amount": "10000.0000000000",
                "capital": "10000.0000000000",
                "total_charges": "10000.0000000000",
                'updated_at': SAMPLE_DATE_2,
                'disbursement_id': "1",
                **other_fields
            },
            {
                "id": "2",
                "uuid": "2-uuid",
                "date_at": "2022-01-02",
                "original_amount": "2000.0000000000",
                "applied_amount": "20000.0000000000",
                "capital": "10000.0000000000",
                "total_charges": "20000.0000000000",
                'updated_at': SAMPLE_DATE_1,
                'disbursement_id': "1",
                **other_fields
            },
            {
                "id": "5",
                "uuid": "uuidtodelete",
                "date_at": "2022-01-05",
                "original_amount": "5000.0000000000",
                "applied_amount": "50000.0000000000",
                "capital": "50000.0000000000",
                "total_charges": "50000.0000000000",
                'updated_at': SAMPLE_DATE_3,
                'disbursement_id': "1",
                **other_fields
            }
        ]

        expected = {
            "payments": expected_payments[:2],
            "total_record": 3,
            "total_pages": 2,
            "per_page": 2,
            "page_number": 1,
        }

        # Run
        result = PaymentsQuerySet.find_payments_by_disbursements_ids(params)

        # Asserts
        assert result == expected
        mock_session.assert_called_once_with()

    @patch(resolve_models_path("mysql.Paginator"))
    @patch(resolve_models_path("mysql.get_now"))
    @patch(resolve_models_path("mysql.Session"))
    def test_find_payments_by_disbursements_ids_exception(
        self,
        mock_session,
        mock_now,
        mock_paginator,
    ):
        # Prepare models and request
        params = {
            "params": {
                "pageNumber": "1",
                "perPage": "2"
            },
            "disbursements_ids": [
                "1"
            ]
        }

        # Mocks
        mock_session.return_value = database_content.current_session
        now = datetime(2022, 1, 5)
        mock_now.return_value = now
        mock_paginator.side_effect = TypeError()

        # Expected
        expected = {
            "payments": [],
            "total_record": 0,
            "total_pages": 1,
            "per_page": 2,
            "page_number": 1,
        }

        # Run
        result = PaymentsQuerySet.find_payments_by_disbursements_ids(params)

        # Asserts
        assert result == expected
        mock_session.assert_called_once_with()
        mock_paginator.assert_called_once()
        mock_paginator.return_value.page.assert_not_called()
 """
