from .task import validate_and_save_otp
from app.core.common.exceptions import InvalidOtpDatalength


class WaldosProcess:
    @staticmethod
    def reverse_of_purchase(data):
        # TODO reverse purchase process
        return data

    @staticmethod
    def store_otp(data: object) -> object:
        """[summary]

        Args:
            data (object): {
                "code_str": "line_credit_str"
            }
        Returns: 200
        """
        if len(data) > 1 or not data:
            raise InvalidOtpDatalength(len(data))

        for code_otp, otp_info in data.items():
            continue

        validate_and_save_otp.delay(code_otp, otp_info)

        return {
            "message": "code otp will be validated"
        }

    @staticmethod
    def store_transaction(data: object) -> object:
        """[summary]
        Args:
            data (object): {
                "code": "string",
                "pos_transaction_id": "string",
                "store": "string",
                "date": "date|yyyy-mm-dd hh:mm:ss",
                "caja": "string",
                "cajero": "string",
                "importe": "string",
                "products": {
                "product_name": {
                    "quantity": "int",
                    "unit_value": "int",
                    "total_value": "int",
                    "reference": "string"
                }
            }
        """
        # 1 validate credit line
        # 2 store products
        # 3 when create disbursemt asociate otp_code
        # 4 all prodcuts will be asociated to code and disbursemet
        # 5 store
