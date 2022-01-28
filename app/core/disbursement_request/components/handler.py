from celery import shared_task
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.infraestructure.queryset import ProductsQuerySet


class ComponentsHandler:
    def __init__(self, **kwargs) -> None:
        """[Class to handler and validade componests]
            Data expected *kwargs:{
                disbursement: object
                component: str
            }
        """
        self.disbursement = kwargs.get('disbursement', None)
        self.component = kwargs.get('component', None)

        self.validate_component = kwargs.get('validate_component', True)
        self.publications_types = []

    def run(self):
        if self.validate_component:
            self._validate_and_get_component(self)
            for publication_type in self.publications_types:
                getattr(ComponentsHandler, publication_type)()
        else:
            getattr(ComponentsHandler, self.component)()

    def _validate_and_get_component(self):
        if not self.disbursement or not self.component:
            return

        product = ProductsQuerySet.find({
            'uuid': self.disbursement.product_id
        })
        if not product:
            return

        notification_config = getattr(product, "notification_config", {})

        is_active = recursive_get(
            notification_config,
            f"{self.component}.is_active",
            default=False
        )
        if is_active:
            self.publications_types = recursive_get(
                notification_config,
                f"{self.component}.types",
                default=[]
            )


@shared_task
def email_partial_refund(disbursemet: dict):
    print("partial_refund")
    pass


@shared_task
def email_full_refund(disbursemet: dict):
    pass


@shared_task
def sms_successful_purchase(disbursemet: dict):
    pass


@shared_task
def sms_partial_refund(disbursemet: dict):
    pass


@shared_task
def sms_full_refund(disbursemet: dict):
    pass


conf_componets = [
    {
        "send_email": {
            "is_active": 1,
            "channel_to_publish": 1,  # VALIDATE,
            "types": [
                "email_partial_refund",
                "email_full_refund",
            ]
        },
        "send_msm":{
            "is_active": 1,
            "channel_to_publish": 1,  # VALIDATE
            "types": [
                "sms_successful_purchase",
                "sms_partial_refund",
                "sms_full_refund"
            ]
        }
    }
]
