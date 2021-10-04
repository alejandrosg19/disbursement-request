from config import redis
from app.core.common.helpers import get_base_records
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    CreditLinesModel
)
from app.core.common.exceptions import (
    NotDisbursementWithCodeOTP,
    InvalidOtpDatalength
)
from app.core.common.utils import (
    get_now,
    parse_date,
    add_or_substract_time,
    str_date
)


class WaldosProcess:
    @staticmethod
    def store_otp(data: object) -> object:
        REDIS_OTP_KEY = 'otp_code_{}'

        """[summary]

        Args:
            data (object): {
                "code_str": "line_credit_str"
            }
        Returns:
            object: [description]
        """
        if len(data) > 1 or not data:
            raise InvalidOtpDatalength(len(data))

        for code_otp, credit_line in data.items():
            continue

        # validate in API, if valid

        otp_key = REDIS_OTP_KEY.format(code_otp)

        redis.set(
            otp_key,
            str(credit_line)
        )
        return 22

    @staticmethod
    def reverse_of_purchase(data: dict) -> dict:

        # disbursements created in the last 10 min______
        date_filter = str_date(add_or_substract_time(
            parse_date(get_now()),
            {"minutes": 10}))

        # Update disbursement and release capitan of line
        filter_disbursement = {
            'otp_code': data.get('code', None),
            'created_at__gte': date_filter
        }
        order_by = '-created_at'

        disbursement = DisbursementQuerySet.find_order(
            filter_disbursement,
            order_by)

        if not disbursement:
            raise NotDisbursementWithCodeOTP

        disbursement = disbursement[0]

        params = {
            'contactId': disbursement.contact_id,
            'disbursedId': disbursement.uuid,
            'state': 'reversed'
        }
        data_to_send = {
            'startDate': get_now()
        }

        DisbursementHandler.change_state(params, data_to_send)

        # information to return______________________________
        contact, _, _ = get_base_records(
            {'contactId': disbursement.contact_id})

        credit_line = CreditLinesModel.find(
            {'id': disbursement.credit_line_id})

        response = {
            'customer_name': contact['name'],
            'credit_line': credit_line.uuid,
            'purchase_id': disbursement.uuid,
            'balance': credit_line.balance,
            'status': 'approved',
            'status_code': '01',
            'created_at': get_now()
        }

        return response
