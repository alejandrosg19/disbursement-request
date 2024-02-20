__all__ = ('CalculateProcess', 'CreateOrUpdatePrepaidItem',)

import uuid
import ast
from constants_and_utils.utils.helpers import recursive_get
from config import settings

from app.core.common.exceptions import ScopeNotFound
from app.core.common.calculate_process.plurall import CalculateProcess as PlurallCalculator
from .default_calculator import CalculateProcess as DefaultCalculator
from .movistar_calculator import CalculateProcess as MovistarCalculator
from .demo_calculator import CalculateProcess as DemoCalculator
from .creditoo import CalculateProcess as CreditooCalculator
from .waldos_motos import CalculateProcess as WaldosMotosCalculator
from app.core.common.infraestructure.queryset import PrepaidQuerySet
from app.core.common.enums import VersionsCalculator, ResourcesCalculator


class CalculateProcess():
    def __init__(self, **args):
        self.source = None
        self.endpoint = ResourcesCalculator.DEBIT.value
        self._select_version_calculator(**args)
        self.calculator_versions = {
            VersionsCalculator.DEFAULT.value: DefaultCalculator,
            VersionsCalculator.MOVISTAR.value: MovistarCalculator,
            VersionsCalculator.LINERU_LITE.value: DemoCalculator,
            VersionsCalculator.WALDOS_MOTOS.value: WaldosMotosCalculator,
            VersionsCalculator.PLURALL.value: PlurallCalculator,
            VersionsCalculator.CREDITOO.value: CreditooCalculator
        }

        args["source"] = self.source
        args["endpoint"] = self.endpoint
        args["calculator_name"] = self.calculator_type.upper()
        self.calculator = self.calculator_versions[self.calculator_type](
            **args)

    def __getattr__(self, name):
        return getattr(self.calculator, name)

    def _select_version_calculator(self, **args):
        self.calculator_type = VersionsCalculator.DEFAULT.value

        if "disbursement" in args:
            self.calculator_type = recursive_get(
                args.get("disbursement")["calculator_config"],
                settings.CALCULATOR_VERSION_PATH,
                default=VersionsCalculator.DEFAULT.value
            )
            self.source = recursive_get(
                args.get("disbursement")["calculator_config"],
                settings.CALCULATOR_VERSION_HOST,
                None
            )
        if "endpoint" in args and args["endpoint"] in ResourcesCalculator.values():
            self.endpoint = args["endpoint"]


class CreateOrUpdatePrepaidItem:
    def run(self,
            disbursement: object,
            data: dict,
            scope: str,
            prepaid_by_date: str = '',
            ) -> dict:
        """[summary]

        Args:
            disbursement (object): [description]
            data (dict): {
                    "scope": "prepaid",
                    "name": "name",
                    "value": 1,
                    "description": "description",
                    "binded_to": "YYYY-MM-DD",
                    "code": 1,
                    "meta_info": "meta_info"
                }
            scope (str): scope

        Returns:
            Object Prepaid
        """

        if scope not in settings.SCOPES_ALLOWED:
            raise ScopeNotFound

        query = {
            "disbursement_id": str(disbursement.id)
        }

        existing_prepaid = PrepaidQuerySet.find(
            query, prepaid_by_date
        )
        if not existing_prepaid:
            items = {
                scope: [data]
            }
            record = {
                "uuid": str(uuid.uuid4()),
                "disbursement_id": str(disbursement.id),
                "items": items
            }
            PrepaidQuerySet.save_record(record)

        else:
            items = ast.literal_eval(str(existing_prepaid.get("items")))
            existing_item = recursive_get(items, scope, [])

            item_exist = next((
                item for item in existing_item if item[
                    "name"] == data["name"]), None)

            if not item_exist:
                existing_item.append(data)

            items[scope] = existing_item
            query = {
                "disbursement_id": str(disbursement.id)
            }
            data_update = {
                "items": items
            }

            return PrepaidQuerySet.update(query, data_update)
