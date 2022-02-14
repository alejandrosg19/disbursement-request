from app.core.common.utils import format_mongo_object
from app.core.common.infraestructure.queryset import ProductsQuerySet
from app.core.disbursement_request.components import tasks


class ComponentsHandler:

    def __init__(self, **kwargs) -> None:
        """[Class to handler and validade componests]
            Data expected *kwargs:{
                disbursement: object
                component: str, name component to execute,
                extra_information: dict,
                validate_component: bool to validate or not component in conf
            }
        """
        # To get data from conf
        self.notification_types = kwargs.get('notification_types', [])
        # Data to buld info
        self.extra_information = kwargs.get('extra_information', {})
        self.disbursement = kwargs.get('disbursement', None)
        self.components_to_execute = []
        self.validate_component = kwargs.get('validate_component', True)

    def run(self):
        if not self.disbursement or not self.notification_types:
            return

        self._validate_and_get_component_from_conf()
        for component_to_execute in self.components_to_execute:
            module = getattr(tasks, component_to_execute, None)
            if module:
                module.delay(
                    disbursement=(
                        self.disbursement
                        if isinstance(self.disbursement, dict)
                        else format_mongo_object(self.disbursement)
                    ),
                    extra_information=self.extra_information
                )

    def _validate_and_get_component_from_conf(self):
        product = ProductsQuerySet.find({
            'uuid': self.disbursement["product_id"]
        })
        if not product:
            return

        notification_config = getattr(product, "notification_config", {})
        if not notification_config:
            return
        for notication in self.notification_types:
            for _, data in notification_config.items():
                if data.get("is_active", None):
                    if notication in data.get("types", []):
                        self.components_to_execute.append(notication)
