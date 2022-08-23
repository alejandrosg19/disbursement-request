from app.core.common.exceptions import (
    BankInformationNotFound,
    EmptyFieldsInBankInformation
)


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')

        if not disbursement.contact_bank:
            raise BankInformationNotFound

        empty_fields = [
            key for key, value in disbursement.contact_bank.items()
            if not value
        ]

        if empty_fields:
            raise EmptyFieldsInBankInformation(", ".join(empty_fields))

        return disbursement
