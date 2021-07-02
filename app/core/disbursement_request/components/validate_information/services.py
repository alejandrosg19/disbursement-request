from app.core.common.exceptions import BankInformationNotFound


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        Service.validate_bank_information(disbursement)

    @staticmethod
    def validate_bank_information(disbursement: object) -> object:
        if not disbursement.contact_bank:
            raise BankInformationNotFound

        return disbursement
