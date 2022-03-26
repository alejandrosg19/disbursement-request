from config import redis
from os import environ
from config.settings import REDIS_OTP_KEY
from config.celery import celery_app
from app.core.common.exceptions import DataOtpNotFound, CouldNotUpdateOtp
from app.core.common.services import OtpServiceApi
from app.core.common.infraestructure.queryset import ExternalProductsQuerySet
from app.core.common.utils import get_now


@celery_app.task(
    name='app.core.products.otp.tasks.validate_and_save_otp',
    queue="celery",
    throws=(DataOtpNotFound,),
    autoretry_for=(DataOtpNotFound,),
    default_retry_delay=3,  # retry in 3 seconds
    retry_kwargs={'max_retries': 3}
)
def validate_and_save_otp(otp_code: str, info: str, ttl: int):
    """[summary]

    Args:
        otp_code (str): 1222
        info (str):1111
        ttl: 12
    """
    code, data = OtpServiceApi.get_otp(otp_code)

    if code not in [200, 400]:
        raise DataOtpNotFound(otp_code)

    if "is_valid" in data and data["is_valid"]:
        ttl = ttl if ttl else int(environ.get(
            'DEFAULT_TTL_OTP', 300))
        otp_key = "{}{}".format(REDIS_OTP_KEY,
                                otp_code
                                )

        if not redis.get(otp_key):
            redis.set(otp_key, str(info), ex=ttl)

    # test Delete
    raise DataOtpNotFound(data)


@celery_app.task(
    name='app.core.products.otp.tasks.update_otp_code_status',
    queue="celery",
    throws=(CouldNotUpdateOtp,),
    autoretry_for=(CouldNotUpdateOtp,),
    default_retry_delay=3,  # retry in 3 seconds
    retry_kwargs={'max_retries': 3}
)
def update_otp_code_status(otp_code: str, state: str):
    """[summary]

    Args:
        otp_code (str): 1222
        info (str):1111
        ttl: 12
    """

    # TODO Waiting for integration with otp service
    # status = OtpServiceApi.post_otp(otp_code, {"state": state})

    # if status not in [200, 400]:
    #     raise CouldNotUpdateOtp(otp_code)


@celery_app.task()
def store_products(products: list, disbursement_uuid: str):
    """[summary]

    Args:
        products (dict): {
                "product_name": {
                    "quantity": "int",
                    "unit_value": "int",
                    "total_value": "int",
                    "reference": "string"
                },
                "product_name_2": {
                    "quantity": "int",
                    "unit_value": "int",
                    "total_value": "int",
                    "reference": "string"
                }
            }
    """
    created_at = get_now()
    for data in products:
        data["created_at"] = created_at
        data["updated_at"] = created_at
        data["returned"] = 0
        data["disbursement_uuid"] = disbursement_uuid

        ExternalProductsQuerySet.save_record(data)
