from typing import Dict, Optional, List
from pydantic import BaseModel, Field

class Item(BaseModel):
    value: float = Field(
        None,
        example=30.0,
        description="Total value per concept")
    bullet_seguro: float = Field(
        None,
        example=30.0,
        description="Value for the concept of bullet_seguro")
    bullet_fng: float = Field(
        None,
        example=0.0,
        description="Value for the concept of bullet_fng")
    cortes: float = Field(
        None,
        example=0.0,
        description="Value for the concept of cortes")
    seguro: float = Field(
        None,
        example=10.0,
        description="Value for the concept of seguro")
    fng: float = Field(
        None,
        example=1.0,
        description="Value for the concept of fng")
    lastpay: float = Field(
        None,
        example=30.0,
        description="Value for the concept of lastpay")
    tec: float = Field(
        None,
        example=30.0,
        description="Value for the concept of technology")
    int: float = Field(
        None,
        example=30.0,
        description="Value for the concept of int")
    date: str = Field(
        None,
        example="2021-07-29",
        description="Date of payment")


class Mora(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Total value for delinquency")
    diario: float = Field(
        None,
        example=0.0,
        description="Daily value by concept")
    accumulated: float = Field(
        None,
        example=0.0,
        description="Accumulated delinquency value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class Interes(BaseModel):
    value: float = Field(
        None,
        example=315.64,
        description="Total value for Interests")
    accumulated: float = Field(
        None,
        example=9384.63,
        description="Accumulated interest value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class Administracion(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Total value for administration")
    accumulated: float = Field(
        None,
        example=16000,
        description="Accumulated administration value")
    iva: float = Field(
        None,
        example=0.0,
        description="IVA value for administration")
    iva_accumulated: float = Field(
        None,
        example=3040.0,
        description="Cumulative IVA value per administration")
    cascade: float = Field(
        None,
        example=0.0,
        description="")
    iva_cascade: float = Field(
        None,
        example=0.0,
        description="")


class Tecnologia(BaseModel):
    value: float = Field(
        None,
        example=800.0,
        description="Total value for Technology")
    accumulated: float = Field(
        None,
        example=24000.0,
        description="Accumulated Technology value")
    iva: float = Field(
        None,
        example=152.0,
        description="IVA value for Technology")
    iva_accumulated: float = Field(
        None,
        example=4560.0,
        description="Cumulative IVA value per Technology")
    cascade: float = Field(
        None,
        example=0.0,
        description="")
    iva_cascade: float = Field(
        None,
        example=0.0,
        description="")


class Seguro(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Total value for insurance")
    accumulated: float = Field(
        None,
        example=2245.0,
        description="Accumulated insurance value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class Capital(BaseModel):
    inicial_periodo: float = Field(
        None,
        example=509068.99,
        description="Initial period value")
    vigente: float = Field(
        None,
        example=500000.00,
        description="Current value")
    cuota: float = Field(
        None,
        example=250000.0,
        description="Value of each installment")
    vencido: float = Field(
        None,
        example=0.0,
        description="Overdue value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class PaymentPlan(BaseModel):
    capital: float = Field(
        None,
        example=250000.0,
        description="Value to capital")
    interes: float = Field(
        None,
        example=9384.63,
        description="Value for the concept of interes")
    administracion: float = Field(
        None,
        example=16000.0,
        description="Value for the concept of administration")
    tecnologia: float = Field(
        None,
        example=24000.0,
        description="Value for the concept of technology")
    seguro: float = Field(
        None,
        example=2245.0,
        description="Value for the concept of insurance")
    iva: float = Field(
        None,
        example=7600.0,
        description="Value for the concept of iva")
    cuota: float = Field(
        None,
        example=309229.63,
        description="Value to quota")
    disponible: float = Field(
        None,
        example=250000.0,
        description="Value available to pay")


class Total(BaseModel):
    mora: float = Field(
        None,
        example=0.0,
        description="Total value for concept of interest")
    administracion: float = Field(
        None,
        example=19040.0,
        description="Total value for concept of administration")
    tecnologia: float = Field(
        None,
        example=28560.0,
        description="Total value for concept of technology")
    seguro: float = Field(
        None,
        example=2245.0,
        description="Total value for concept of insurance")


class Day(BaseModel):
    mora: float = Field(
        None,
        example=0.0,
        description="value mora")


class DayPay(BaseModel):
    value: float = Field(
        None,
        example=309229.63,
        description="Amount to be paid")
    total: float = Field(
        None,
        example=559229.63,
        description="Total amount to pay")
    date: str = Field(
        None,
        example="2021-07-29",
        description="Payment date")
    last_quota: float = Field(
        None,
        example=0.0,
        description="Amount to pay for arrears")

class ListConcepts(BaseModel):
    payments: Optional[float] = Field(
        None,
        example=0.0,
        description="Value of payments made")
    item: Optional[Item]
    mora: Optional[Mora]
    cobranza: Optional[float] = Field(
        None,
        example=0.0,
        description="")
    interes: Optional[Interes]
    administracion: Optional[Administracion]
    tecnologia: Optional[Tecnologia]
    seguro: Optional[Seguro]
    saldo: Optional[float] = Field(
        None,
        example=0.0,
        description="Balance pending to pay")
    capital: Optional[Capital]
    paymentplan: Optional[PaymentPlan]
    total: Optional[Total]
    pago: Optional[Dict[str, float]] = Field(
        None,
        example={"0": 0.0},
        description="Value of each payment"
        )
    day: Optional[Day]
    daypay: Optional[DayPay]


class PaymentPlanResponse(BaseModel):
    numbers: Optional[List[ListConcepts]]
    
    
class GeneralInformationRedeableCharges(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Charge for the charge"
    )
    taxes: float = Field(
        None,
        example=0.0,
        description="Tax for the charge"
    )
    total: float = Field(
        None,
        example=0.0,
        description="Total to pay per charge"
    )


class RedeableCharges(BaseModel):
    mora: GeneralInformationRedeableCharges
    seguro: GeneralInformationRedeableCharges
    interes: GeneralInformationRedeableCharges
    admonitracion: GeneralInformationRedeableCharges
    tecnologia: GeneralInformationRedeableCharges