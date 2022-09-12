from config import logger
from app.core.common.infraestructure.queryset import PaymentsQuerySet


def delete_payments(is_delete: bool = False):
    list_payments = []
    data_paymets = []
    disbursements_ids = PaymentsQuerySet.get_duplicate_payments()

    # getting duplicate payments__________________________________
    for object_disbursed in disbursements_ids:
        payment_request_id = object_disbursed['payment_request_id']
        disbursement_id = object_disbursed['disbursement_id']

        list_payments = PaymentsQuerySet.filter_records(
            {'payment_request_id': payment_request_id,
             'disbursement_id': disbursement_id},
            ['id'],
            order=True
        )

        # The first payment is separated from the duplicates_____
        list_payments.pop(0)

        data_paymets.append({payment_request_id: list_payments})

        # Eliminating duplicate payments_________________________
        if is_delete:
            for payment in list_payments:
                PaymentsQuerySet.delete({'id': payment['id']})

    data_to_print = "{}{}{}".format(
        "Successfully deleted payments: "
        if is_delete
        else "List of payments to delete:",
        "\n",
        data_paymets,
    )

    logger.info(data_to_print)
