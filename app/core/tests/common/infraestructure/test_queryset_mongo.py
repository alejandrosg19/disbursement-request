import json
import datetime
from json import dumps
from unittest import TestCase
from unittest.mock import Mock, patch
from mongoengine import connect, disconnect
from app.core.common.infraestructure.queryset import (
    PaymentMethodsSqlQuerySet,
    PaymentRequestSqlQuerySet
)
from app.core.common.models.mongo import (
    PaymentMethods,
    PaymentRequest
)
from app.core.common.utils import (
    add_or_substract_time,
    format_mongo_object,
    get_now, parse_date
)


def resolve_models_path(resource: str) -> str:
    return f"app.core.common.models.{resource}"


data = {
    "uuid": "uuid1",
    "credit_line_id": "credit_line_id1",
    "sign": "sign1",
    "date_to_calculate": datetime.datetime(2022, 11, 4, 0, 0),
    "freezed_on": datetime.datetime(2022, 11, 4, 0, 0),
    "amount": 1000.1,
    "reference": "reference1",
    "amount_applied": 1000.1,
    "disbursement_id": "disbursement_id1",
    "contact_id": "contact_id1",
    "payment_id": 1,
    "payment_method_id": 1,
    "user_id": 1,
    "is_debit": 1,
    "meta_request": "meta_request1",
    "meta_calculator": "meta_calculator1",
    "application_amount": "application_amount1",
    "is_calculated": 1
}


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
        assert type(result) == list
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
        assert result[0] == json.loads(record.to_json())
        assert type(result[0]) == dict

        # Close
        PaymentRequest.drop_collection()

    def test_update(self):
        # Prepare model and request
        PaymentRequest.drop_collection()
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
