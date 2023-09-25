from bson.objectid import ObjectId
from app.core.common.models.mongo import (
    CreditLinesModel,
    DisbursementsModel
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    ContactsModel
)


def delete_credit_lines():
    lines = CreditLinesQuerySet.find_all({})

    for credit_line in lines:

        disbursements = DisbursementQuerySet.find_all({
            'credit_line_id': str(credit_line.id)
        })
        contact = ContactsModel.find({
            'id': ObjectId(credit_line.contact_id)
        })

        if contact:
            continue

        credit_line = CreditLinesModel.objects(uid=credit_line.uid).first()
        credit_line.delete()

        for disbursed in disbursements:
            credit_line = DisbursementsModel.objects(uid=disbursed.uid).first()
            credit_line.delete()
