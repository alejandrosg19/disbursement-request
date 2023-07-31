from typing import Optional
from pydantic import BaseModel, Field


class EmailTemplateSerializer(BaseModel):
    data: Optional[dict] = Field(
        None,
        example={
            "params": {
                "email": "slug",
                "data": {
                    "name": "{name} {second_name}",
                    "motorcycle": "motorcycle",
                    "capital": "tu saldo es {capital}",
                    "hook": "hook",
                    "snipett": "Your snipett."
                },
                "to": {
                    " {name}": "{email}"
                },
                "appendToSubject": "{name}, ..."
            },
            "vars_to_map": {
                "name": "path to find name value",
                "second_name": "path to find second_name value"
            }
        }
    )
