from distutils.util import strtobool
from dataclasses import dataclass
import hashlib
import json


@dataclass
class GeneralPaymentInfo:
    date: str
    amount: int
    reference: str
    payment_reference: int
    is_debit: bool


@dataclass
class GeneralCommonPayment:
    date: str
    amount: int
    reference: str
    disbursement_id: int
    is_debit: bool
    user: str
    credit_reference: str


class PaymentDriver:
    driver_data = {}
    child_class_name = ''

    def __init__(self, driver_data, incoming_data, child_class_name, payment_method_id) -> None:
        self.driver_data = driver_data
        self.driver_data['full_message'] = incoming_data
        self.child_class_name = child_class_name
        self.payment_method_id = payment_method_id

    def get_date(self):
        return self.driver_data['date']

    def get_amount(self):
        return self.driver_data['amount']

    def get_reference(self):
        return self.driver_data['reference']

    def get_payment_reference(self):
        return self.driver_data['payment_reference']

    def get_full_message(self):
        return self.driver_data['full_message']

    def get_json(self):
        return json.dumps(self.driver_data['full_message'])

    def is_debit(self):
        if ('is_debit' in self.driver_data and self.driver_data[
                'is_debit'] is not None):
            is_debit = self.driver_data['is_debit']
            return bool(strtobool(is_debit))

        return False

    def get_who_send_payment(self):
        user_id = 0
        if 'user' in self.driver_data['full_message']:
            user_id = self.driver_data['full_message']['user']
        return user_id

    def get_child_class_name(self):
        return self.child_class_name

    def check_disbursement_proof(self):
        if 'disbursement_proof' not in self.driver_data['full_message']:
            raise ValueError('no disbursement proof attached')
        if self.driver_data['full_message']['disbursement_proof'] is None:
            raise ValueError('disbursement proof empty')

    def check_bank_info(self):
        if 'bank_info' not in self.driver_data['full_message']:
            raise ValueError('no info bank attached')

        bank_info = self.driver_data['full_message']['bank_info']
        bank_keys_allowed = [
            'destination_account_owner_name',
            'destination_bank_key',
            'destination_bank_name',
            'destination_account_type',
            'destination_account_num',
            'origin_bank_name',
            'origin_account_type',
            'origin_account_num'
        ]

        for allowed_key in bank_keys_allowed:
            if allowed_key not in bank_info:
                error = f'The key {allowed_key} do not exist in bank_info'
                raise ValueError(error)

    def get_payment_method_id(self):
        return self.payment_method_id

    def get_data_signature(self):
        raise NotImplementedError

    def valid_signature(self):
        raise NotImplementedError

    def transaction_approved(self):
        raise NotImplementedError

    def extra_info_validation(self):
        pass  # NOSONAR


class CommonManual(PaymentDriver):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, child_class_name, payment_method_id) -> None:
        reference = incoming_data.get("disbursement_id", None)
        if not reference:
            reference = incoming_data['credit_reference']
        self.data = {
            'date': incoming_data['date'],
            'amount': incoming_data['amount'],
            'reference': reference,
            'payment_reference': incoming_data['reference'],
            'is_debit': 'False'
        }
        if 'is_debit' in incoming_data:
            self.data['is_debit'] = incoming_data['is_debit']
        super().__init__(self.data, incoming_data, child_class_name, payment_method_id)

    def get_data_signature(self):
        return hashlib.sha256(self.get_json().encode('utf-8')).hexdigest()

    def valid_signature(self):
        return True

    def transaction_approved(self):
        return True


class Bancolombia(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class ClipPayments(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class BancolombiaManual(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class PagomanualBancomer(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-03',
            'amount': '23000',
            'reference': 13383758017,
            'is_debit': 'true',
            'disbursement_id': '23432',
            'user': '22'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(
            incoming_data,
            self.__class__.__name__,
            payment_method_id
        )


class PseManual(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class CuentaBBVA(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class CuentaBancoAzteca(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class DemoManual(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class DebitoBancolombiaManual(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class DebitoBancodeBogotaManual(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class DataLogicManual(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class PlurallPowwi(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class PlurallDale(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class Occidente(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class CorresponsalBancolombia(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class CorresponsalGrupoAval(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class Efecty(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class PuntoRed(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class DebitoAutomatico(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class Condonacion(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class HipotheticalBank(PaymentDriver):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'disbursement_proof': 's3 path to file',
            'bank_info': {
                'destination_account_owner_name': 'str',
                'destination_bank_key': 'str',
                'destination_bank_name': 'str',
                'destination_account_type': 'str',
                'destination_account_num': 'str',
                'origin_bank_name': 'str',
                'origin_account_type': 'str',
                'origin_account_num': 'str',
            },
            'more data........'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        self.data = {
            'date': incoming_data['date'],
            'amount': incoming_data['amount'],
            'reference': incoming_data['reference'],
            'payment_reference': incoming_data['payment_reference']
        }
        super().__init__(self.data, incoming_data,
                         self.__class__.__name__, payment_method_id)

    def get_data_signature(self):
        return hashlib.sha256(self.get_json().encode('utf-8')).hexdigest()

    def valid_signature(self):
        return True

    def transaction_approved(self):
        return True

    def extra_info_validation(self):
        self.check_bank_info()
        self.check_disbursement_proof()


class StpService(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': reference_payment,
            'is_debit': 'true',
            'credit_reference': '23423423', # credit line uid
            'user': '2423'
        }
    """

    def __init__(self,
                 incoming_data: dict or GeneralCommonPayment,
                 payment_method_id: str) -> None:

        incoming_data["disbursement_id"] = incoming_data.pop(
            "credit_reference")

        super().__init__(incoming_data,
                         self.__class__.__name__,
                         payment_method_id
                         )


class RecaudoPorFacturacion(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class Pse(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)


class PagomanualBancomer(CommonManual):
    """[summary]
        'Driver example'
        {
            'date': '2021-02-02',
            'amount': '230000',
            'reference': 103383758017,
            'is_debit': 'true',
            'disbursement_id': '23423423',
            'user': '2423'
        }
    """
    data = {}

    def __init__(self, incoming_data, payment_method_id) -> None:
        super().__init__(incoming_data, self.__class__.__name__, payment_method_id)
