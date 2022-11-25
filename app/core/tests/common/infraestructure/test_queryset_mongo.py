import datetime
from unittest import TestCase
from unittest.mock import Mock, patch
from mongoengine import connect, disconnect

from app.core.common.infraestructure.queryset import PaymentTypeSqlQuerySet, PaymentsReturnQuerySet, ProductsQuerySet
from app.core.common.models.mongo import PaymentTypes, ProductsModel, PaymentReturns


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

        # Prepare model and request
        PaymentReturns.drop_collection()

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Expected
        expected = {
            "created_at": str(now),
            "id": "1",
            "amount": "1000.0000000000",
            "description": "description1",
            "payment_request_id": "1",
            "refundable": "1",
            "created_by": "None",
            "incoming_bank_id": "1",
            "outbound_bank_id": "2",
            "refunded_at": "None",
            "refunded_by": "None",
            "updated_at": str(now)
        }
        save_to_mongo = {
            "amount": "1000.0000000000",
            "description": "description1",
            "payment_request_id": "1",
            "refundable": "1",
            "incoming_bank_id": "1",
            "outbound_bank_id": "2",
        }

        PaymentReturns(**save_to_mongo).save()

        # Run
        result = PaymentsReturnQuerySet.find({'payment_request_id': '1'})

        # Asserts
        expected['id'] = result['id']
        assert result == expected
        assert type(result) == dict
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 2

        # Close
        PaymentReturns.drop_collection()

    @patch('app.core.common.base_classes.get_now')
    def test_find_all(self, mock_get_now):

        # Prepare model and request
        PaymentReturns.drop_collection()
        query = {
            'refundable': '1'
        }
        is_not_order = None

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Expected
        expected = [{
            "amount": "3000.0000000000",
            "description": "description3",
            "payment_request_id": "3",
            "refundable": "1",
            "created_at": str(now),
            'created_by': 'None',
            'incoming_bank_id': 'None',
            'outbound_bank_id': 'None',
            'refunded_at': 'None',
            'refunded_by': 'None',
            'updated_at': 'None'
        }]
        save_to_mongo = {
            "amount": "3000.0000000000",
            "description": "description3",
            "payment_request_id": "3",
            "refundable": "1",
            "created_at": str(now),
            'created_by': None,
            'deleted_at': None,
            'incoming_bank_id': None,
            'outbound_bank_id': None,
            'refunded_at': None,
            'refunded_by': None,
        }
        """ save_to_mongo_two = {
            "amount": "1000.0000000000",
            "description": "description1",
            "payment_request_id": "1",
            "refundable": "1",
            "created_at": str(now),
            'created_by': None,
            'deleted_at': None,
            'incoming_bank_id': None,
            'outbound_bank_id': None,
            'refunded_at': None,
            'refunded_by': None,
            'updated_at': None
        }, """

        PaymentReturns(**save_to_mongo).save()
        # PaymentReturns(**save_to_mongo_two).save()

        # Run
        result = PaymentsReturnQuerySet.find_all(query, is_not_order)

        # Asserts
        expected[0]['id'] = result[0]['id']
        expected[0]['updated_at'] = result[0]['updated_at']
        assert type(result) == list
        assert expected == result
        mock_get_now.assert_called_once_with()

    @patch('app.core.common.base_classes.get_now')
    def test_update(self, mock_get_now):

        PaymentReturns.drop_collection()

        # Prepare mock
        now = datetime.datetime(2022, 1, 1)
        mock_get_now.return_value = now

        # Prepare models and request
        query = {
            'description': 'description2'
        }
        data = {
            'description': 'description2.0'
        }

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
            "description": "description2.0",
            "amount": "2000.0000000000",
            "payment_request_id": '2',
            "refundable": '0',
            "created_at": now,
            **other_fields
        }
        save_to_mongo = {
            "description": "description2",
            "amount": "2000.0000000000",
            "payment_request_id": '2',
            "refundable": '0',
            "created_at": now,
            'updated_at': now,
            **other_fields
        }

        PaymentReturns(**save_to_mongo).save()

        # Run
        result = PaymentsReturnQuerySet.update(query, data)

        # Asserts
        expected_attrs['id'] = result.id
        expected_attrs['updated_at'] = result.updated_at
        assert type(result) == PaymentReturns
        for key in expected_attrs.keys():
            assert getattr(result, key) == expected_attrs[key]
        mock_get_now.assert_called_once_with()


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

        # Prepare model, request and expected
        expected = {
            'uuid': '6d47e2ba-6cd9-11ed-a1eb-0242ac120002',
            'name': 'En linea',
            'created_at': str(now),
            'updated_at': str(now),
            'deleted_at': 'None',
            'created_by': 'None',
            'updated_by': 'None',
            'deleted_by': 'None'
        }
        save_to_mongo = {
            'uuid': '6d47e2ba-6cd9-11ed-a1eb-0242ac120002',
            'name': 'En linea',
        }

        # Save to mongo and run query
        PaymentTypes(**save_to_mongo).save()
        result = PaymentTypeSqlQuerySet.find({'name': 'En linea'})

        # Asserts
        expected['id'] = result['id']
        assert result == expected
        assert type(result) == dict
        mock_get_now.assert_called_with()
        assert mock_get_now.call_count == 2

        # Close
        PaymentTypes.drop_collection()
