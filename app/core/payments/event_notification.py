
from app.core.common.infraestructure.queryset import DisbursementQuerySet


class EventNotification:

    @staticmethod
    def notify_quota_paid(disbursement: object) -> dict:
        updated_disbursement = DisbursementQuerySet \
            .find({'id': disbursement.id})

        quotas = []
        for quota in updated_disbursement.quotas:
            if not quota['deleted_at'] and quota['is_late'] == 0:
                quotas.append(quota)

        if not quotas:
            return {
                "quotas": quotas
            }
        last_quota = quotas[-1]

        data = {
            'application': str(disbursement.id),
            'lastQuotaPaid': {
                'quotaNumber': last_quota['quota_number'],
                'lateTill': last_quota['late_till'],
                'startDate': last_quota['start_date'],
                'paymentDate': last_quota['payment_date']
            }
        }
        # TODO carry out response process and send data to sns
        return data
