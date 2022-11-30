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
    ProductsQuerySet
)
from app.core.common.models.mongo import PaymentTypes, Payments, ProductsModel, PaymentReturns
from app.core.common.utils import format_mongo_object

payment_to_mongo = {
    'uuid': 'uuid_1',
    'payment_request_id': 1,
    'disbursement_id': 'disbursement_id_1',
    'date_at': datetime.datetime(2022, 3, 4),
    'original_amount': 100,
    'applied_amount': 50,
    'capital': 50,
    'total_charges': 0,
    'debt_left': '',
    'meta_charges': 'meta_charges_1',
    'meta_calculate': 'meta_calculate_1',
}

payment_to_mongo_two = {
    'uuid': 'uuid_2',
    'payment_request_id': 1,
    'disbursement_id': 'disbursement_id_1',
    'date_at': datetime.datetime(2022, 3, 4),
    'original_amount': 600,
    'applied_amount': 100,
    'capital': 500,
    'total_charges': 0,
    'debt_left': '',
    'meta_charges': 'meta_charges_1',
    'meta_calculate': 'meta_calculate_1',
}

payment_return_to_mongo = {
    "amount": 8000,
    "description": "description1",
    "payment_request_id": 1,
    "refundable": 0,
    "incoming_bank_id": 1,
    "outbound_bank_id": 2,
}

payment_return_to_mongo_two = {
    "amount": 3000,
    "description": "description2",
    "payment_request_id": 2,
    "refundable": 0,
}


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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        record = PaymentReturns(**payment_return_to_mongo).save()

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

        # Prepare model and request
        query = {
            'refundable': 0
        }
        is_not_order = None

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        record = PaymentReturns(**payment_return_to_mongo).save()
        record_two = PaymentReturns(**payment_return_to_mongo_two).save()

        expected = [format_mongo_object(record), format_mongo_object(record_two)]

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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare models and request
        query = {
            'description': 'description1'
        }
        data = {
            'description': 'description2'
        }

        # Prepare expected and save
        record = PaymentReturns(**payment_return_to_mongo).save()

        # Run
        result = PaymentsReturnQuerySet.update(query, data)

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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        save_to_mongo = {
            'uuid': 'uuid_1',
            'payment_request_id': 1,
            'disbursement_id': 'disbursement_id_1',
            'date_at': datetime.datetime(2022, 3, 4),
            'original_amount': 100,
            'applied_amount': 50,
            'capital': 50,
            'total_charges': 0,
            'debt_left': '',
            'meta_charges': 'meta_charges_1',
            'meta_calculate': 'meta_calculate_1',
        }
        save_to_mongo_two = {
            'uuid': 'uuid_2',
            'payment_request_id': 1,
            'disbursement_id': 'disbursement_id_1',
            'date_at': datetime.datetime(2022, 3, 4),
            'original_amount': 600,
            'applied_amount': 100,
            'capital': 500,
            'total_charges': 0,
            'debt_left': '',
            'meta_charges': 'meta_charges_1',
            'meta_calculate': 'meta_calculate_1',
        }

        # Save to mongo and run query
        record = Payments(**save_to_mongo).save()
        record_two = Payments(**save_to_mongo_two).save()
        result = PaymentsQuerySet.find('2022-03-04', {'payment_request_id': 1})

        expected = [format_mongo_object(record), format_mongo_object(record_two)]

        # Asserts
        assert result == expected
        assert type(result) == list
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 4

        # Close
        Payments.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_find_first(self, mock_get_now):

        Payments.drop_collection()

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        save_to_mongo = {
            'uuid': 'uuid_1',
            'payment_request_id': 1,
            'disbursement_id': 'disbursement_id_1',
            'date_at': datetime.datetime(2022, 3, 4),
            'original_amount': 100,
            'applied_amount': 50,
            'capital': 50,
            'total_charges': 0,
            'debt_left': '',
            'meta_charges': 'meta_charges_1',
            'meta_calculate': 'meta_calculate_1',
        }
        save_to_mongo_two = {
            'uuid': 'uuid_1',
            'payment_request_id': 72,
            'disbursement_id': 'disbursement_id_1',
            'date_at': '2022-03-04',
            'original_amount': 600,
            'applied_amount': 100,
            'capital': 600,
            'total_charges': 0,
            'debt_left': '',
            'meta_charges': 'meta_charges_1',
            'meta_calculate': 'meta_calculate_1',
        }

        # Save to mongo and run query
        record = Payments(**save_to_mongo).save()
        Payments(**save_to_mongo_two).save()
        result = PaymentsQuerySet.find_first(
            {'uuid': 'uuid_1'})

        # Asserts
        assert result == format_mongo_object(record)
        assert type(result) == dict
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 4

        # Close
        Payments.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_find_payments_by_disbursements_ids(self, mock_get_now):

        Payments.drop_collection()

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save

        # TODO Add others disbursements_ids
        # Save to mongo and run query
        record = Payments(**payment_to_mongo).save()
        record_two = Payments(**payment_to_mongo_two).save()
        result = PaymentsQuerySet.find_payments_by_disbursements_ids(
            {'disbursements_ids': ['disbursement_id_1'], "params": {"perPage": 1}})
        result_two = PaymentsQuerySet.find_payments_by_disbursements_ids(
            {'disbursements_ids': ['disbursement_id_1'], "params": {"perPage": 1, "pageNumber": 2}})
        result_three = PaymentsQuerySet.find_payments_by_disbursements_ids(
            {'disbursements_ids': ['disbursement_id_1'], "params": {"perPage": 2}})

        expected = {
            'payments': [format_mongo_object(record)],
            'total_record': 1,
            'total_pages': 2,
            'per_page': 1,
            'page_number': 1
        }

        expected_two = {
            'payments': [format_mongo_object(record_two)],
            'total_record': 1,
            'total_pages': 2,
            'per_page': 1,
            'page_number': 2
        }

        expected_three = {
            'payments': [format_mongo_object(record), format_mongo_object(record_two)],
            'total_record': 2,
            'total_pages': 1,
            'per_page': 2,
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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        # Save to mongo and run query
        record = Payments(**payment_to_mongo).save()
        record_two = Payments(**payment_to_mongo_two).save()
        result = PaymentsQuerySet.find_all({'payment_request_id': 1})

        expected = [format_mongo_object(record), format_mongo_object(record_two)]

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

        Payments(**payment_to_mongo).save()

        # Expected
        expected = {
            **payment_to_mongo,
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
        record = Payments(**payment_to_mongo).save()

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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare models and request
        query = {
            'payment_request_id': 1,
        }
        data = {
            'capital': 25,
            'applied_amount': 175,
        }

        # Prepare expected and save
        record = Payments(**payment_to_mongo).save()

        # Run
        result = PaymentsQuerySet.update(query, data)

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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        record = Payments(**payment_to_mongo).save()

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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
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
        payment_to_mongo_two['created_at'] = datetime.datetime(2022, 3, 4)

        # Save to mongo and run query
        Payments(**payment_to_mongo).save()
        Payments(**payment_to_mongo_two).save()
        result = PaymentsQuerySet.filter_records(
            {'payment_request_id': 1},
            {'capital', 'original_amount'},
            False)

        result_ordered = PaymentsQuerySet.filter_records(
            {'payment_request_id': 1},
            {'capital', 'original_amount'},
            True)

        result_two = PaymentsQuerySet.filter_records(
            {'uuid': 'uuid_1'},
            {'uuid', 'disbursement_id', 'total_charges'},
            False)

        # Asserts
        for i, data in enumerate(result, start=0):
            expected[i]['id'] = data['id']

        for i, data in enumerate(result_two, start=0):
            expected_two[i]['id'] = data['id']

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

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare expected and save
        expected = [{
            'payment_request_id': 1,
            'disbursement_id': 'disbursement_id_1',
        }, {
            'payment_request_id': 2,
            'disbursement_id': 'disbursement_id_2',
        }]
        payment_to_mongo_two['payment_request_id'] = 2
        payment_to_mongo_two['disbursement_id'] = 'disbursement_id_2'
        # Save to mongo and run query
        Payments(**payment_to_mongo).save()
        Payments(**payment_to_mongo).save()
        Payments(**payment_to_mongo_two).save()
        Payments(**payment_to_mongo_two).save()
        result = PaymentsQuerySet.get_duplicate_payments()

        # Asserts
        assert result == expected
        assert type(result) == list
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 6

        # Close
        Payments.drop_collection()
