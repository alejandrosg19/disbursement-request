from config import redis
from config.settings import REDIS_OTP_KEY
from config.celery import celery_app

from app.core.common.exceptions import DataOtpNotFound
from app.core.common.services import OtpServiceApi


@celery_app.task(
    name='app.core.products.waldos.tasks.validate_and_save_otp',
    queue="celery",
    autoretry_for=(DataOtpNotFound,),
    default_retry_delay=3,  # retry in 5 seconds
    retry_kwargs={'max_retries': 3}
)
def validate_and_save_otp(otp_code: str, info: str):
    """[summary]

    Args:
        otp_code (str): 1222
        info (str):1111
    """
    code, data = OtpServiceApi.get_otp(otp_code)

    if code not in [200, 400]:
        raise DataOtpNotFound(otp_code)

    otp_key = "{}{}".format(REDIS_OTP_KEY,
                            otp_code
                            )
    redis.set(otp_key, str(info))

    #foo = eval(redis.get(otp_key))
