from pydantic import BaseModel, Field
from typing import Optional, List

from app.core.serializers.payments import *


""" class InfoConstants(BaseModel):
    administracion_constant: Optional[int] = Field(
        ...,
        example=160000,
        description="Value to pay of the constant administration")
    seguro_constant: Optional[int] = Field(
        ...,
        example=44.9,
        description="Value to pay of the constant insurance")
    interes_constant: Optional[int] = Field(
        ...,
        example=0.25,
        description="Value to pay of the constant interest")
    iva_constant: Optional[int] = Field(
        ...,
        example=0.10,
        description="Value to pay of the constant periods")


class InfoSavesuccessfullySave(BaseModel):
    message: str = Field(
        None,
        example="data saved successfully",
        description="The information has been saved successfully")


class Infotaxes(BaseModel):
    code: Optional[str] = Field(
        None,
        example="iva",
        description="Tax code")
    name: Optional[str] = Field(
        None,
        example="iva",
        description="Tax name")
    tax: Optional[int] = Field(
        None,
        example="",
        description="Tax percentage")
    base: Optional[int] = Field(
        None,
        example="",
        description="Basis for obtaining the tax value")
    val: Optional[int] = Field(
        None,
        example="",
        description="Total value of the tax")


class InfoChargesDetail(BaseModel):
    code: str = Field(
        None,
        example="administracion",
        description="Code of the charge to apply")
    name: str = Field(
        None,
        example="administracion",
        description="Name of the charge to apply")
    quantity: int = Field(
        None,
        example=1,
        description="Amount of charge to apply")
    unity_price: int = Field(
        None,
        example=0,
        description="Unit price per charge")
    base: int = Field(
        None,
        example=0,
        description="Basis for the collection of the charge")
    discount: int = Field(
        None,
        example=0,
        description="Discount value")
    neto: int = Field(
        None,
        example=0,
        description="Neto per unit of charge with discount")
    total_taxes: int = Field(
        None,
        example=0,
        description="Total per charge")
    total: int = Field(
        None,
        example=0,
        description="Total amount to pay for charges")
    taxes: Optional[List[Infotaxes]]
 """