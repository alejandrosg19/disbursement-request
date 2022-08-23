
from unittest import TestCase
from app.core.common.exceptions import BankInformationNotFound, EmptyFieldsInBankInformation

from app.core.common.models.mongo import DisbursementsModel
from app.core.disbursement_request.components.bank_account_record_check.services import Service


class TestService(TestCase):

    def test_service_exception(self):
        # Prepare model and request
        kwargs = {
            "disbursement": DisbursementsModel(
                contact_bank=None
            )
        }

        # Run and assert
        self.assertRaises(BankInformationNotFound, Service.run, **kwargs)

    def test_service_empty_fields(self):
        # Prepare model and request
        empty_fields = ("here", "andhere")
        kwargs = {
            "disbursement": DisbursementsModel(
                contact_bank={
                    "i": "have",
                    "empty": "fields",
                    **{f: None for f in empty_fields}
                }
            )
        }

        # Run and assert
        with self.assertRaises(EmptyFieldsInBankInformation) as context:
            Service.run(**kwargs)
        assert ", ".join(empty_fields) == str(context.exception)

    def test_service_ok(self):
        # Prepare model and request
        kwargs = {
            "disbursement": DisbursementsModel(
                contact_bank={
                    "i": "donthave",
                    "empty": "fields",
                }
            )
        }

        # Run
        result = Service.run(**kwargs)

        # Asserts
        assert result == kwargs['disbursement']
