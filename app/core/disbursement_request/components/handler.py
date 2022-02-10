from constants_and_utils.utils.helpers import recursive_get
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
        self.notification_type = kwargs.get('notification_type', "")

        self.extra_information = kwargs.get('extra_information', {})
        self.disbursement = kwargs.get('disbursement', None)
        self.components_to_execute = []
        self.validate_component = kwargs.get('validate_component', True)

    def run(self):
        if not self.disbursement or not self.notification_type:
            return

        if self.validate_component:
            self._validate_and_get_component_from_conf()
        else:
            self.components_to_execute = [self.notification_type]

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
            'uuid': self.disbursement.product_id
        })
        if not product:
            return

        notification_config = getattr(product, "notification_config", {})

        is_active = recursive_get(
            notification_config,
            f"{self.notification_type}.is_active",
            default=False
        )

        if is_active:
            self.components_to_execute = recursive_get(
                notification_config,
                f"{self.notification_type}.types",
                default=False
            )
