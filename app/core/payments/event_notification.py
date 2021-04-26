
from app.core.common.infraestructure.queryset import ApplicationQuotas


class event_notification:

    @staticmethod
    def notify_quota_paid(disbursement: object) -> dict:
        # hardcode in application payments query because the payments
        # table in MySQL does not have the id of mongo's disbursement
        query_quotas = {
            # 'application_id': disbursement.id,
            'application_id': 96,
            'deleted_at': None,
            'is_late': 0,
        }
        order_by = "application_quotas.id  desc"
        quotas = ApplicationQuotas.find_and_order(query_quotas, order_by)

        if not quotas:
            return quotas
        last_quota = quotas[0]

        data = {
            'application': disbursement.id,
            'lastQuotaPaid': {
                'quotaNumber': last_quota['quota_number'],
                'lateTill': last_quota['late_till'],
                'startDate': last_quota['start_date'],
                'paymentDate': last_quota['payment_date']
            }
        }
        # TODO carry out response process and send data to sns
        return data
