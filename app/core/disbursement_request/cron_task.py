import os
from config import logger
from datetime import datetime
from celery import shared_task
from app.core.common.utils import (
    parse_date,
    get_now,
    add_or_substract_time,
    meta_date,
)
from app.core.common.enums import DisbursementStatus
from app.core.common.models.mongo import DisbursementsModel
from app.core.common.infraestructure.queryset import ProductsQuerySet
from app.core.disbursement_request.event_notification import notify_about_to_be_late_or_after


class NotifyApplicationsCloseToLateOrAfter():

    def handle(self) -> dict:
        logger.info("Execute NotifyApplicationsCloseToLateOrAfter")
        product_to_notify = ProductsQuerySet. \
            find_all_query({"notify_app__exists": True})

        if not product_to_notify:
            return {}

        for product in product_to_notify:
            dates = self.get_dates_from_days(product.notify_app)
            uids, apps = self.get_apps(dates, product.uuid)
            data_to_log = {
                "task": "NotifyApplicationsCloseToLateOrAfter",
                "product": product.uuid,
                "dates": dates,
                "apps": uids
            }
            logger.info(data_to_log)
            notify.delay(apps, dates)

    def get_dates_from_days(self, notify_app: str) -> dict:
        notify_app = dict(notify_app)
        days_before_late = notify_app["daysCloseToLate"]
        days_after_late = notify_app["daysOverdue"]
        only_dates = []
        dates_with_config = {}

        for day in days_before_late:
            date_to_search = meta_date(add_or_substract_time(
                parse_date(get_now()), {"days": day}), True)
            only_dates.append(date_to_search)
            dates_with_config[date_to_search] = {
                'days': day,
                'date': date_to_search,
                'type': 'close'
            }

        for day in days_after_late:
            date_to_search = meta_date(add_or_substract_time(
                parse_date(get_now()), {"days": day}, "sum"), True)
            only_dates.append(date_to_search)
            dates_with_config[date_to_search] = {
                'days': day,
                'date': date_to_search,
                'type': 'overdue'
            }

        return {
            'onlyDates': only_dates,
            'datesWithConfig': dates_with_config
        }

    def get_apps(self, dates: dict, product_uuid: str) -> tuple:
        only_dates = dates['onlyDates']
        data_to_publish = []
        apps = []
        disbursements = DisbursementsModel._get_collection().find({
            'is_active': True,
            'flow_state': DisbursementStatus.DISBURSED.value,
            'quotas.payment_date': {"$in": only_dates},
            'product_id': product_uuid
        })

        for app in disbursements:
            app = self.update_json_fields(app)
            result_quota = [quota for quota in app['quotas']
                            if (quota[
                                'payment_date'] in only_dates and quota[
                                    'is_late'] != 0)]

            data_to_publish.append({
                'application': app,
                'quota': result_quota[0] if result_quota else []
            })
            apps.append(app.get('uid'))

        return apps, data_to_publish

    def update_json_fields(self, app: dict) -> dict:
        app['id'] = str(app['_id'])
        app.pop('_id')
        for key, value in app.items():
            if isinstance(value, datetime):
                app[key] = str(value)
        return app


@shared_task()
def notify(data_to_publish: dict, dates: dict):
    dates_with_config = dates['datesWithConfig']
    for value in data_to_publish:
        app = value['application']
        quota = value['quota']
        date_configuration = dates_with_config[quota['payment_date']]
        if (str(os.environ.get('APP_ENV', None) != 'local')):
            notify_about_to_be_late_or_after.delay(
                app, quota, date_configuration)


@shared_task
def check_notify_applications_close_to_late_or_after():
    return
    # notify_applications = NotifyApplicationsCloseToLateOrAfter()
    # notify_applications.handle()
