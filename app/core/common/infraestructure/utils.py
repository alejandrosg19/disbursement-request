import random
from app.core.common.enums import CreditLineStatus
from app.core.common import utils
from app.core.common.infraestructure.queryset import DisbursementQuerySet


class credit_line_utils:
    @staticmethod
    def to_api(product, credit_line):
        info_credit_line = {
            f"{product}": {
                'amounts': [
                    {
                        'amountAllowed': credit_line.amount_allowed,
                        'amountEnabled': credit_line.amount_enabled,
                        'base': credit_line.base,
                        'balance': credit_line.balance
                    }
                ],
                'id': str(credit_line.id),
                'credit_line': int(credit_line.uid),
                'is_active': credit_line.is_active,
                'is_blocked': credit_line.is_blocked,
                'line_state': credit_line.state,
                'max_quotas_allowed': credit_line.max_quotas_allowed,
                'credit_request': credit_line.credit_request_id
            }
        }
        return info_credit_line

    @staticmethod
    def uid_validation(uid):
        incoming_uid = list(uid)
        incoming_verification_digit = str(incoming_uid[-1])
        verification_digit = number_luhn.get_validation_digit(incoming_uid)
        return int(incoming_verification_digit) == verification_digit

    @staticmethod
    def valid_base(amount, min_value, max_value):
        num_amount = int(amount)
        if not (num_amount >= min_value and num_amount <= max_value):
            num_amount = None
        return num_amount

    @staticmethod
    def valid_quotas(quotas, min_quotas, max_quotas):
        num_quotas = int(quotas)
        max_range = int(max_quotas) + 1
        min_range = int(min_quotas)
        if not (num_quotas in range(min_range, max_range)):
            num_quotas = None
        return num_quotas

    @staticmethod
    def valid_days(days):
        pay_day = int(days)
        if not (pay_day in range(1, (28 + 1))):
            pay_day = None
        return pay_day

    @staticmethod
    def valid_amount_allowed(amount, min_value, max_value, credit_line):
        allowed_new = int(amount)
        if not (allowed_new >= min_value and allowed_new <= max_value):
            return None

        new_enabled = allowed_new - credit_line['balance']

        return {
            'allowed': allowed_new,
            'enabled': 0 if new_enabled < 0 else new_enabled
        }

    @staticmethod
    def valid_is_active(credit_line):
        is_active = True
        if not credit_line.is_active:
            is_active = False
        return is_active

    @staticmethod
    def valid_is_blocked(credit_line):
        is_blocked = False
        if credit_line.is_blocked:
            is_blocked = True
        return is_blocked

    @staticmethod
    def valid_state(credit_line):
        state = credit_line.state
        if state != CreditLineStatus.ALLOWED.value:
            state = None
        return state

    @staticmethod
    def valid_balance(credit_line):
        balance = int(credit_line.balance)
        if balance == 0:
            balance = None
        return balance

    @staticmethod
    def valid_max_quotas_allowed(credit_line, quotas):
        valid_quotas = credit_line.max_quotas_allowed - quotas
        if valid_quotas < 0:
            valid_quotas = None
        return True if valid_quotas == 0 else valid_quotas


class disbursement_utils:
    @staticmethod
    def query_update_calculator_config(query_set, data):
        query = {}
        for key, value in data.items():
            new_key = f'{query_set}__{key}__'
            query[new_key] = value
        return query

    @staticmethod
    def get_json_disbursements(disbursements):
        data_disbursements = {}
        for app in disbursements:
            data_disbursements[app["uuid"]] = disbursement_utils \
                .clear_information(utils.format_mongo_object(app))
        return data_disbursements

    @staticmethod
    def valid_contact(contact, disbursement):
        belongs = True
        if disbursement.contact_id != contact:
            belongs = False
        return belongs

    @staticmethod
    def valid_state(states, disbursement):
        in_state = None
        for state in states:
            if disbursement.flow_state == state.value:
                in_state = state.name
        return in_state

    @staticmethod
    def clear_information(data: dict, info_to_add: list = None,
                          info_to_exclude: list = None) -> list:
        common_info_to_clean = [
            "request_date",
            "updated_at",
            "created_at",
            "uuid",
            "id",
            "contact_id",
            "product_id",
            "credit_line_id"
        ]

        if info_to_add:
            for item in info_to_add:
                common_info_to_clean.append(item)

        if info_to_exclude:
            for index in range(len(info_to_exclude)):
                common_info_to_clean.pop(index)

        for item in common_info_to_clean:
            if item in data:
                data.pop(item)

        return data

    @staticmethod
    def get_random_number(number_length):
        is_unique = False
        uid_candidate = None

        while(not is_unique):
            uid_candidate = (disbursement_utils.
                             generate_random_number_in_range(number_length))
            is_unique = (True if DisbursementQuerySet.find(
                {'uid': uid_candidate}) is None else False)

        return uid_candidate

    @staticmethod
    def generate_random_number_in_range(number_length):
        array_nums = [random.randint(0, 9) for _ in range(number_length)]
        uid_candidate = ''.join([str(num) for num in array_nums])
        return uid_candidate

    @staticmethod
    def generate_random_number(prefix):
        array_nums = [random.randint(0, 9) for _ in range(6)]
        uid_candidate = str(prefix) + ''.join([str(num) for num in array_nums])
        return uid_candidate


class number_luhn:

    @staticmethod
    def get_number(prefix, uids):
        is_unique = False
        uid_candidate = None
        uids_list = number_luhn.uids_list(uids)
        while(not is_unique):
            uid_candidate = number_luhn.number_candidate(prefix)
            is_unique = (uid_candidate not in uids_list)
        return uid_candidate

    @staticmethod
    def uids_list(uids):
        uids_list = []
        for uid in uids:
            uids_list.append(uid['uid'])
        return uids_list

    @staticmethod
    def number_candidate(prefix):
        uid_candidate = 0
        uid_candidate = number_luhn.get_broad_random_num(prefix)
        validation_digit = number_luhn.get_validation_digit(uid_candidate)
        uid_candidate = list(uid_candidate)
        uid_candidate[-1] = validation_digit
        uid_candidate = "".join(map(str, uid_candidate))
        return uid_candidate

    @staticmethod
    def get_broad_random_num(prefix):
        low_limit = 999
        mid_limit = 999999
        high_limit = 999999999
        num = random.randint(1, 9)
        if num >= 1 and num <= 3:
            num = random.randint(1, low_limit)
        elif num >= 4 and num <= 6:
            num = random.randint(1000, mid_limit)
        else:
            num = random.randint(1000000, high_limit)
        num = str(prefix) + str(num).rjust(len(str(high_limit)), '0')
        return num

    @staticmethod
    def get_validation_digit(uid):
        sum_value = 0
        i = sum_value
        uid = list(uid)
        uid[-1] = 0
        numbers_uid = uid[::-1]
        for number in numbers_uid:
            i += 1
            number = int(number)
            modulo = divmod(((number * 2) if (i % 2 == 0) else number), 10)
            for posicion in modulo:
                sum_value += posicion
        return (10 - (sum_value % 10)) % 10
