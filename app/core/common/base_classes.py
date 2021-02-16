from mongoengine import (
    DateTimeField
)
from .utils import get_now


class BaseDocument:
    """Document base to inherit all models

    Attributes:
        updated_at (datetime.datetime)
        created_at (datetime.datetime)
        deleted_at (datetime.datetime)
    """
    updated_at = DateTimeField(required=False)
    created_at = DateTimeField(required=False)
    deleted_at = DateTimeField(required=False)

    def clean(self):
        """It is executed after calling the save method"""
        if not self.created_at:
            self.created_at = get_now()
        self.updated_at = get_now()
