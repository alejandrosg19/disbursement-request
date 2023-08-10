from app.core.common.utils import format_mongo_object
from app.core.disbursement_request.components import tasks
from app.core.common.infraestructure.queryset import ProductsQuerySet, CreditLinesQuerySet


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
        # Data to buld information
        self.extra_information = kwargs.get('extra_information', {})
        self.disbursement = kwargs.get('disbursement', None)
        self.credit_line = kwargs.get('credit_line', None)
        self.components_to_execute = []
        self.validate_component = kwargs.get('validate_component', True)

        self.extra_information_notificacion = {}

    def run(self):
        if self.credit_line:
            self.credit_line = (
                self.credit_line
                if isinstance(self.credit_line, dict)
                else format_mongo_object(self.credit_line)
            )
        if (not self.disbursement or not
                self.notification_types) and not self.credit_line:
            return

        self._validate_and_get_component_from_conf()
        self._execute_components()

    def _validate_and_get_component_from_conf(self):
        product_id = ""
        if self.disbursement:
            product_id = self.disbursement["product_id"]

        elif self.credit_line:
            if not self.credit_line.get("product_id", None):
                credit_info = CreditLinesQuerySet.find(
                    {"uid": self.credit_line["uid"]})
                product_id = credit_info["product_id"]
            else:
                product_id = self.credit_line["product_id"]

        product = ProductsQuerySet.find({
            'uuid': product_id
        })
        if not product:
            return

        notification_config = getattr(product, "notification_config", {})
        if not notification_config:
            return

        self._execute_notifications(notification_config)

    def _execute_notifications(self, notification_config: dict):
        for notication in self.notification_types:
            for _, data in notification_config.items():
                if data.get(notication, 0) != 0:
                    if notication not in self.components_to_execute:
                        self.components_to_execute.append(notication)
                        self.extra_information_notificacion.update({
                            notication: data.get(notication, 0)
                        })
                    continue  # NOSONAR

    def _execute_components(self):
        for component_to_execute in self.components_to_execute:
            module = getattr(tasks, component_to_execute, None)
            if module:
                module.delay(
                    disbursement=(
                        self.disbursement
                        if isinstance(self.disbursement, dict)
                        else format_mongo_object(self.disbursement)
                    ),
                    credit_line=(
                        self.credit_line
                        if isinstance(self.credit_line, dict)
                        else format_mongo_object(self.credit_line)
                    ),
                    extra_information=self.extra_information,
                    component_information=self.extra_information_notificacion.get(
                        component_to_execute, None)
                )
