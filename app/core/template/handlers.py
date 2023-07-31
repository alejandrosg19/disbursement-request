
from app.core.common.infraestructure.queryset import TemplateQuerySet
from app.core.common.exceptions import TemplateNotFound


class TemplateHandler:
    @staticmethod
    def get(name) -> object:
        template = TemplateQuerySet.find({"name": name})
        if not template:
            raise TemplateNotFound(name)
        return template["data"] if template else []

    @staticmethod
    def create(name, data) -> object:
        template = TemplateQuerySet.find({"name": name})
        if template:
            return template["data"]

        data_to_save = {
            "name": name,
            "data": data
        }
        return TemplateQuerySet.save_record(data_to_save)["data"]

    @staticmethod
    def update(name, data) -> object:
        template = TemplateQuerySet.find({"name": name})
        if not template:
            raise TemplateNotFound(name)

        template = TemplateQuerySet.update({"name": name}, {"data": data})
        return template["data"]
