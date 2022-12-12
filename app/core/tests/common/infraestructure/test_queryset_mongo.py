import datetime
from json import dumps
import json
from unittest import TestCase
from unittest.mock import Mock, patch
from mongoengine import connect, disconnect

from app.core.common.infraestructure.queryset import (
    PaymentTypeSqlQuerySet,
    PaymentsQuerySet,
    PaymentsReturnQuerySet,
    ProductsQuerySet,
    PaymentMethodsSqlQuerySet,
    PaymentRequestSqlQuerySet
)
from app.core.common.models.mongo import (
    PaymentTypes,
    Payments,
    ProductsModel,
    PaymentReturns,
    PaymentRequest,
    PaymentMethods
)
from app.core.common.utils import add_or_substract_time, format_mongo_object, get_now, parse_date
from app.core.tests import handler


def resolve_models_path(resource: str) -> str:
    return f"app.core.common.models.{resource}"


class TestProductsQuerySet(TestCase):
    @classmethod
    def setUpClass(cls):
        disconnect()
        connect('mongoenginetest', host='mongomock://localhost')

    @classmethod
    def tearDownClass(cls):
        disconnect()

    @patch(resolve_models_path("mongo.NotifyTransaction.notify"))
    def test_save_record(self, mock_notify: Mock):
        # Prepare model and request
        ProductsModel.drop_collection()
        data = {
            "any_type": "iam type1",
            "any_type2": 2,
            "any_type3": 3.1,
            "any_type4": {"4": "cuatro"},
        }

        # Run
        record = ProductsQuerySet.save_record(data)

        # Checking database
        products = ProductsModel.objects()
        record_in_db = products[0]

        # Asserts
        assert record_in_db == record
        assert len(products) == 1
        mock_notify.assert_called_with(record)

        # Close
        ProductsModel.drop_collection()

    def test_find(self,):
        # Prepare model and request
        ProductsModel.drop_collection()
        record = ProductsModel(soy_prueba={"iam": 1}).save()
        ProductsModel(soy_prueba_dos={"iam": 2}).save()

        # Run
        result = ProductsQuerySet.find({"soy_prueba__ne": None})

        # Checking database
        products = ProductsModel.objects()

        # Asserts
        assert len(products) == 2
        assert result == record
        assert type(result) == ProductsModel

        # Close
        ProductsModel.drop_collection()

    def test_find_all_no_format(self):
        # Prepare model and request
        ProductsModel.drop_collection()

        data = [
            dict(soy_prueba={"iam": 1}),
            dict(soy_prueba_dos={"iam": 1})
        ]
        [ProductsModel(**d).save() for d in data]
        is_format = False

        # Run
        result = ProductsQuerySet.find_all(is_format)

        expected = [
            {**data[0], "_id": result[0]['_id']},
            {**data[1], "_id": result[1]['_id']}
        ]

        # Checking database
        products = ProductsModel.objects()

        assert len(products) == len(result) == 2
        assert result[0] in expected
        assert result[1] in expected

        # Close
        ProductsModel.drop_collection()

    def test_find_all_with_format(self):
        # Prepare model and request
        ProductsModel.drop_collection()

        data = [
            dict(soy_prueba={"iam": 1}),
            dict(soy_prueba_dos={"iam": 1})
        ]
        [ProductsModel(**d).save() for d in data]
        is_format = True

        # Run
        result = ProductsQuerySet.find_all(is_format)

        # Checking database
        products = ProductsModel.objects()

        assert len(products) == len(result) == 2
        assert result[0] in products
        assert result[1] in products

        # Close
        ProductsModel.drop_collection()


class TestPaymentMethodsSqlQuerySet(TestCase):
    @classmethod
    def setUpClass(cls):
        disconnect()
        connect('mongoenginetest', host='mongomock://localhost')

    @classmethod
    def tearDownClass(cls):
        disconnect()

    def test_find(self,):
        # Prepare model and request
        PaymentMethods.drop_collection()
        data = {
            'uuid': 'uuid1',
            'name': 'name1',
            'banks_id': 1,
            'payment_type_id': 1,
        }
        record = PaymentMethods(**data).save()

        # Run
        result = PaymentMethodsSqlQuerySet.find({"uuid": "uuid1"})

        # Checking database
        payment_methods = PaymentMethods.objects()

        # Asserts
        assert len(payment_methods) == 1
        assert result == format_mongo_object(record)
        assert type(result) == dict

        # Close
        PaymentMethods.drop_collection()

    def test_return_all_data(self,):
        # Prepare model and request
        PaymentMethods.drop_collection()
        data1 = {
            'uuid': 'uuid1',
            'name': 'name1',
            'banks_id': 1,
            'payment_type_id': 1,
        }
        data2 = {
            'uuid': 'uuid2',
            'name': 'name2',
            'banks_id': 1,
            'payment_type_id': 1,
        }
        record1 = PaymentMethods(**data1).save()
        record2 = PaymentMethods(**data2).save()

        # Expected
        expected = [format_mongo_object(record1), format_mongo_object(record2)]

        # Run
        result = PaymentMethodsSqlQuerySet.return_all_data()

        # Checking database
        payment_methods = PaymentMethods.objects()

        # Asserts
        assert len(payment_methods) == 2
        assert result == expected
        assert type(result) == list

        # Close
        PaymentMethods.drop_collection()


class TestPaymentRequestSqlQuerySet(TestCase):
    @classmethod
    def setUpClass(cls):
        disconnect()
        connect('mongoenginetest', host='mongomock://localhost')

    @classmethod
    def tearDownClass(cls):
        disconnect()

    def test_find_obj(self,):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()

        # Run
        result = PaymentRequestSqlQuerySet.find(
            {"uuid": "uuid1"}, True)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert result == record
        assert type(result) == PaymentRequest

        # Close
        PaymentRequest.drop_collection()

    def test_find_no_obj(self,):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()

        # Run
        result = PaymentRequestSqlQuerySet.find(
            {"uuid": "uuid1"})

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert result == format_mongo_object(record)
        assert type(result) == dict

        # Close
        PaymentRequest.drop_collection()

    def test_find_by_query_obj(self,):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()

        # Run
        query = {"uuid": "uuid1", "credit_line_id": "credit_line_id1"}
        result = PaymentRequestSqlQuerySet.find_by_query(query, True)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert result == record
        assert type(result) == PaymentRequest

        # Close
        PaymentRequest.drop_collection()

    def test_find_by_query_no_obj(self,):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()

        # Run
        query = {"uuid": "uuid1", "credit_line_id": "credit_line_id1"}
        result = PaymentRequestSqlQuerySet.find_by_query(query)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert result == format_mongo_object(record)
        assert type(result) == dict

        # Close
        PaymentRequest.drop_collection()

    def test_find_all_by_query(self,):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request

        PaymentRequest(**data).save()

        # Expected
        expected = [data]

        # Run
        query = {"uuid": "uuid1", "credit_line_id": "credit_line_id1"}
        result = PaymentRequestSqlQuerySet.find_all_by_query(query)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        for key in expected[0].keys():
            assert getattr(result[0], key) == expected[0][key]

        # Close
        PaymentRequest.drop_collection()

    @patch(resolve_models_path("mongo.AWS"), {'payment_bucket': "bucket-test"})
    @patch(resolve_models_path("mongo.get_now"))
    @patch(resolve_models_path("mongo.meta_date"))
    @patch(resolve_models_path("mongo.S3ServiceProvider.put"))
    def test_save_meta(self, mock_put_file: Mock, mock_meta_date: Mock, mock_get_now: Mock):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request

        query = {
            "uuid": "uuid1",
            "credit_line_id": "credit_line_id1"
        }
        data_s3 = {
            'soy': 'data',
            'de': 'prueba',
        }
        column = "meta_request"  # or meta_calculator

        # Mocks
        bucket = 'bucket-test'
        mock_meta_date.return_value = 'meta_date'
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now
        file_path = "payment_request/{}/{}/sign1.json".format(
            column,
            mock_meta_date.return_value
        )

        PaymentRequest(**data).save()

        # Expected
        expected = {
            **data,
            "meta_request": file_path,
            "updated_at": now
        }

        # Run
        result = PaymentRequestSqlQuerySet.save_meta(query, column, data_s3)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert type(result) == PaymentRequest
        for key in expected.keys():
            assert getattr(result, key) == expected[key]

        mock_put_file.assert_called_once_with(
            dumps(data_s3),
            file_path,
            bucket
        )
        mock_meta_date.assert_called_once_with()
        mock_get_now.assert_called_once_with()

        # Close
        PaymentRequest.drop_collection()

    @patch(resolve_models_path("mongo.AWS"), {'payment_bucket': "bucket-test"})
    @patch(resolve_models_path("mongo.S3ServiceProvider.get"))
    def test_get_meta(self, mock_get_file: Mock):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()
        query = {"uuid": "uuid1"}

        # Mocks
        column = "meta_request"  # or meta_calculator
        bucket = 'bucket-test'
        data_s3 = {
            'soy': 'data',
            'de': 'prueba',
        }
        file_path = getattr(record, column)
        mock_get_file.return_value = json.dumps(data_s3)

        # Expected
        expected = {**data_s3}

        # Run
        result = PaymentRequestSqlQuerySet.get_meta(query, column)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert type(result) == dict
        assert result == expected

        mock_get_file.assert_called_once_with(
            file_path,
            bucket
        )

        # Close
        PaymentRequest.drop_collection()

    def test_save_record(self,):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request

        # Run
        result = PaymentRequestSqlQuerySet.save_record(data)

        # Checking database
        payment_request = PaymentRequest.objects()
        record_in_db = payment_request[0]

        # Asserts
        assert format_mongo_object(record_in_db) == result
        assert len(payment_request) == 1

        # Close
        PaymentRequest.drop_collection()

    def test_find_all_by_query_date(self):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()

        # Run
        query = {
            "date_from": get_now(),
            "date_to": add_or_substract_time(
                parse_date(get_now()), {"days": 1}, "sum"),
        }
        result = PaymentRequestSqlQuerySet.find_all_by_query_date(query)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert result[0] == record
        assert type(result[0]) == PaymentRequest

        # Close
        PaymentRequest.drop_collection()

    def test_update(self):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()
        query = {"uuid": "uuid1"}
        data_update = {"amount": 2000.0}

        # Run
        result = PaymentRequestSqlQuerySet.update(query, data_update)

        # Expected
        expected = {
            **format_mongo_object(record),
            **data_update,
            "updated_at": get_now()
        }

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert format_mongo_object(result) == expected
        assert type(result) == PaymentRequest

        # Close
        PaymentRequest.drop_collection()

    def test_delete(self):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        record = PaymentRequest(**data).save()
        query = {"uuid": "uuid1"}

        # Run
        result = PaymentRequestSqlQuerySet.delete(query)
        format_result = format_mongo_object(result)

        # Expected
        expected = {
            **format_mongo_object(record),
            "deleted_at": format_result['deleted_at']
        }

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert format_result == expected
        assert type(result) == PaymentRequest

        # Close
        PaymentRequest.drop_collection()

    def test_get_unprocessed_payments(self):
        # Prepare model and request
        PaymentRequest.drop_collection()
        data = handler.data_payment_request
        PaymentRequest(**data).save()

        # Run
        result = PaymentRequestSqlQuerySet.get_unprocessed_payments()
        print("result", result)

        # Checking database
        payment_request = PaymentRequest.objects()

        # Asserts
        assert len(payment_request) == 1
        assert type(result) == list

        # Close
        PaymentRequest.drop_collection()


class TestPaymentReturnsQuerySet(TestCase):
    @classmethod
    def setUpClass(cls):
        disconnect()
        connect('mongoenginetest', host='mongomock://localhost')

    @classmethod
    def tearDownClass(cls):
        disconnect()

    @patch('app.core.common.base_classes.get_now')
    def test_find(self, mock_get_now):
        PaymentReturns.drop_collection()
        data = handler.payment_return_to_mongo

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        record = PaymentReturns(**data).save()

        # Run
        result = PaymentsReturnQuerySet.find({"payment_request_id": 1})

        # Asserts
        assert result == format_mongo_object(record)
        assert type(result) == dict
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 2

        # Close
        PaymentReturns.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_find_all(self, mock_get_now):
        PaymentReturns.drop_collection()
        data = handler.payment_return_to_mongo
        data2 = handler.payment_return_to_mongo_two

        # Prepare model and request
        query = {
            'refundable': 0
        }
        is_not_order = None

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        record = PaymentReturns(**data).save()
        record_two = PaymentReturns(**data2).save()

        expected = [format_mongo_object(
            record), format_mongo_object(record_two)]

        # Run
        result = PaymentsReturnQuerySet.find_all(query, is_not_order)

        # Asserts
        assert type(result) == list
        assert expected == result
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 4

    @patch('app.core.common.base_classes.get_now')
    def test_update(self, mock_get_now):
        PaymentReturns.drop_collection()
        data = handler.payment_return_to_mongo

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare models and request
        query = {
            'description': 'description1'
        }
        data_update = {
            'description': 'description2'
        }

        # Prepare expected and save
        record = PaymentReturns(**data).save()

        # Run
        result = PaymentsReturnQuerySet.update(query, data_update)

        # Asserts
        record.updated_at = result.updated_at
        record.description = result.description
        assert type(result) == PaymentReturns
        assert format_mongo_object(record) == format_mongo_object(result)
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 2


class TestPaymentTypeQuerySet(TestCase):
    @classmethod
    def setUpClass(cls):
        disconnect()
        connect('mongoenginetest', host='mongomock://localhost')

    @classmethod
    def tearDownClass(cls):
        disconnect()

    @patch('app.core.common.base_classes.get_now')
    def test_find(self, mock_get_now):

        PaymentTypes.drop_collection()

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        save_to_mongo = {
            'uuid': '6d47e2ba-6cd9-11ed-a1eb-0242ac120002',
            'name': 'En linea',
        }

        # Save to mongo and run query
        record = PaymentTypes(**save_to_mongo).save()
        result = PaymentTypeSqlQuerySet.find({'name': 'En linea'})

        # Asserts
        assert result == format_mongo_object(record)
        assert type(result) == dict
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 2

        # Close
        PaymentTypes.drop_collection()


class TestPaymentsQuerySet(TestCase):
    @classmethod
    def setUpClass(cls):
        disconnect()
        connect('mongoenginetest', host='mongomock://localhost')

    @classmethod
    def tearDownClass(cls):
        disconnect()

    @patch('app.core.common.base_classes.get_now')
    def test_find(self, mock_get_now):

        Payments.drop_collection()
        data = handler.payment_to_mongo
        data2 = handler.payment_to_mongo_two
        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected, save to mongo and run query
        record = Payments(**data).save()
        record_two = Payments(**data2).save()
        result = PaymentsQuerySet.find('2022-03-04', {'payment_request_id': 1})

        expected = [format_mongo_object(
            record), format_mongo_object(record_two)]

        # Asserts
        assert result == expected
        assert type(result) == list
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 3

        # Close
        Payments.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_find_first(self, mock_get_now):

        Payments.drop_collection()
        data = handler.payment_to_mongo
        data2 = handler.payment_to_mongo_two

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Save to mongo and run query
        record = Payments(**data).save()
        Payments(**data2).save()
        result = PaymentsQuerySet.find_first(
            {'uuid': 'uuid_1'})

        # Asserts
        assert result == format_mongo_object(record)
        assert type(result) == dict
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 3

        # Close
        Payments.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_find_payments_by_disbursements_ids(self, mock_get_now):

        Payments.drop_collection()
        data = handler.payment_to_mongo
        data2 = handler.payment_to_mongo_two

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # TODO Add others disbursements_ids
        # Prepare expected, save to mongo and run query
        record = Payments(**data).save()
        record_two = Payments(**data2).save()
        result = PaymentsQuerySet.find_payments_by_disbursements_ids(
            {'disbursements_ids': ['disbursement_id_1'], "params": {"perPage": 1}})
        result_two = PaymentsQuerySet.find_payments_by_disbursements_ids(
            {'disbursements_ids': ['disbursement_id_2'], "params": {"perPage": 1, "pageNumber": 1}})
        result_three = PaymentsQuerySet.find_payments_by_disbursements_ids(
            {'disbursements_ids': ['disbursement_id_1', 'disbursement_id_2'], "params": {"perPage": 1}})

        expected = {
            'payments': [format_mongo_object(record)],
            'total_record': 1,
            'total_pages': 1,
            'per_page': 1,
            'page_number': 1
        }

        expected_two = {
            'payments': [format_mongo_object(record_two)],
            'total_record': 1,
            'total_pages': 1,
            'per_page': 1,
            'page_number': 1
        }

        expected_three = {
            'payments': [format_mongo_object(record_two)],
            'total_record': 1,
            'total_pages': 2,
            'per_page': 1,
            'page_number': 1
        }

        # Asserts perPage 1
        assert result == expected
        # Asserts perPage 1, pageNumber 2
        assert result_two == expected_two
        # Asserts perPage 2
        assert result_three == expected_three
        assert type(result) == dict
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 3

        # Close
        Payments.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_find_all(self, mock_get_now):

        Payments.drop_collection()
        data = handler.payment_to_mongo
        data2 = handler.payment_to_mongo_two

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected, save to mongo and run query
        record = Payments(**data).save()
        record_two = Payments(**data2).save()
        result = PaymentsQuerySet.find_all({'payment_request_id': 1})

        expected = [format_mongo_object(
            record), format_mongo_object(record_two)]

        # Asserts
        for i, data in enumerate(result, start=0):
            expected[i]['id'] = data['id']
        assert result == expected
        assert type(result) == list
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 3

        # Close
        Payments.drop_collection()

    @patch(resolve_models_path("mongo.AWS"), {'payment_bucket': "bucket-test"})
    @patch(resolve_models_path("mongo.get_now"))
    @patch(resolve_models_path("mongo.meta_date"))
    @patch(resolve_models_path("mongo.S3ServiceProvider.put"))
    def test_save_meta(self, mock_put_file: Mock, mock_meta_date: Mock, mock_get_now: Mock):
        # Prepare model and request
        Payments.drop_collection()
        data = handler.payment_to_mongo

        query = {
            "uuid": "uuid_1",
        }
        data_s3 = {
            'soy': 'data',
            'de': 'prueba',
        }
        column = "meta_calculate"  # or meta_charges

        # Mocks
        bucket = 'bucket-test'
        mock_meta_date.return_value = 'meta_date'
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now
        file_path = "payments/{}/{}/uuid_1.json".format(
            column,
            mock_meta_date.return_value
        )

        Payments(**data).save()

        # Expected
        expected = {
            **data,
            "meta_calculate": file_path,
            "updated_at": now
        }

        # Run
        result = PaymentsQuerySet.save_meta(query, column, data_s3)

        # Checking database
        payments = Payments.objects()

        # Asserts
        assert len(payments) == 1
        assert type(result) == Payments
        for key in expected.keys():
            assert getattr(result, key) == expected[key]

        mock_put_file.assert_called_once_with(
            dumps(data_s3),
            file_path,
            bucket
        )
        mock_meta_date.assert_called_once_with()
        mock_get_now.assert_called_once_with()

        # Close
        Payments.drop_collection()

    @patch(resolve_models_path("mongo.AWS"), {'payment_bucket': "bucket-test"})
    @patch(resolve_models_path("mongo.S3ServiceProvider.get"))
    def test_get_meta(self, mock_get_file: Mock):
        # Prepare model and request
        Payments.drop_collection()
        data = handler.payment_to_mongo
        record = Payments(**data).save()

        # Mocks
        column = "meta_calculate"  # or meta_charges
        bucket = 'bucket-test'
        data_s3 = {
            "soy": "data",
            "de": "prueba",
        }
        file_path = getattr(record, column)
        mock_get_file.return_value = json.dumps(data_s3)

        # Expected
        expected = str(data_s3).replace("'", '"')

        # Run
        result = PaymentsQuerySet.get_meta(file_path)

        # Checking database
        payments = Payments.objects()

        # Asserts
        assert len(payments) == 1
        assert type(result) == str
        assert result == expected

        mock_get_file.assert_called_once_with(
            file_path,
            bucket
        )

        # Close
        Payments.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_update(self, mock_get_now):
        Payments.drop_collection()
        data = handler.payment_to_mongo

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare models and request
        query = {
            'payment_request_id': 1,
        }
        data_update = {
            'capital': 25,
            'applied_amount': 175,
        }

        # Prepare expected, save to mongo and run query
        record = Payments(**data).save()

        # Run
        result = PaymentsQuerySet.update(query, data_update)

        # Asserts
        record.updated_at = result.updated_at
        record.capital = result.capital
        record.applied_amount = result.applied_amount
        assert type(result) == Payments
        assert format_mongo_object(record) == format_mongo_object(result)
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 2

    @patch('app.core.common.base_classes.get_now')
    def test_delete(self, mock_get_now):
        Payments.drop_collection()
        data = handler.payment_to_mongo

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected, save to mongo and run query
        record = Payments(**data).save()

        # Run
        result = PaymentsQuerySet.delete({'payment_request_id': 1})

        # Asserts
        record.deleted_at = result.deleted_at
        assert type(result) == Payments
        assert format_mongo_object(record) == format_mongo_object(result)
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 2

    @patch('app.core.common.base_classes.get_now')
    def test_filter_records(self, mock_get_now):

        Payments.drop_collection()
        data = handler.payment_to_mongo
        data2 = handler.payment_to_mongo_two

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected, save to mongo and run query
        res1 = {
            'original_amount': 100.0,
            'capital': 50.0,
        }
        res2 = {
            'original_amount': 600.0,
            'capital': 500.0,
        }
        expected = [res1, res2]
        expected_two = [{
            'uuid': 'uuid_1',
            'disbursement_id': 'disbursement_id_1',
            'total_charges': 0.0,
        }]
        expected_ordered = [res2, res1]

        # Include 'created_at' for ordering tests
        data2['created_at'] = datetime.datetime(2022, 3, 4)

        # Save to mongo and run query
        Payments(**data).save()
        Payments(**data2).save()
        result = PaymentsQuerySet.filter_records(
            {'payment_request_id': 1},
            {'capital', 'original_amount', 'uuid'},
            False)

        result_ordered = PaymentsQuerySet.filter_records(
            {'payment_request_id': 1},
            {'capital', 'original_amount', 'uuid'},
            True)

        result_two = PaymentsQuerySet.filter_records(
            {'uuid': 'uuid_1'},
            {'uuid', 'disbursement_id', 'total_charges'},
            False)

        # Asserts
        for i, data in enumerate(result, start=0):
            expected[i]['uuid'] = data['uuid']

        for i, data in enumerate(result_two, start=0):
            expected_two[i]['uuid'] = data['uuid']

        assert result == expected
        assert result_ordered == expected_ordered
        assert result_two == expected_two
        assert type(result) == list
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 3

        # Close
        Payments.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_get_duplicate_payments(self, mock_get_now):

        Payments.drop_collection()
        data = handler.payment_to_mongo
        data2 = handler.payment_to_mongo_two

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected, save to mongo and run query
        expected = [{
            'payment_request_id': 1,
            'disbursement_id': 'disbursement_id_1',
        }, {
            'payment_request_id': 2,
            'disbursement_id': 'disbursement_id_2',
        }]
        data2['payment_request_id'] = 2
        data2['disbursement_id'] = 'disbursement_id_2'
        # Save to mongo and run query
        Payments(**data).save()
        Payments(**data).save()
        Payments(**data2).save()
        Payments(**data2).save()
        result = PaymentsQuerySet.get_duplicate_payments()

        # Asserts
        assert result == expected
        assert type(result) == list
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 6

        # Close
        Payments.drop_collection()
