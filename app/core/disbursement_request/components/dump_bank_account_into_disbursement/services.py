from os import environ
from app.core.common.helpers import get_base_records
from app.core.common.services import BankAccountApi
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.exceptions import MissingInfoBankAccount


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')

        contact, _, _ = get_base_records(
            {'contactId': disbursement.contact_id})

        doc_num = contact['document']
        bank_info = BankAccountApi.get_data_info_bank(doc_num)

        bank_account_url = environ.get("SERVICE_BANK_ACCOUNT_URL", None)
        if not bank_info:
            raise MissingInfoBankAccount(doc_num, bank_account_url)

        accounts = bank_info.get("accounts", [])
        if not accounts:
            raise MissingInfoBankAccount(doc_num, bank_account_url)

        account = accounts[0]
        full_name = "{} {}".format(
            bank_info.get("name", ""),
            bank_info.get("last_name", ""),
        )
        data_bank = {
            "destination_account_owner_name": full_name,
            "destination_bank_key": account.get("bank_uuid", "N/A"),
            "destination_bank_name": account.get("bank_name", "N/A"),
            "destination_account_type": account.get("account_type", "N/A"),
            "destination_account_num":  account.get("account_number_clean", "N/A"),
            "origin_bank_name": "N/A",
            "origin_account_type": "N/A",
            "origin_account_num": "N/A",
        }
        params = {
            'contactId': disbursement.contact_id,
            'disbursedId': disbursement.uid,
        }
        DisbursementHandler.update_bank_info(params, data_bank)
        return disbursement
