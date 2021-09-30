from config import redis

class WaldosProcess:
    @staticmethod
    def reverse_of_purchase(data):
        # TODO reverse purchase process
        return data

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
