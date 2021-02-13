from pydantic import BaseModel


class CreateDisbursementSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class PaymentPlanSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class CreateCreditLineSerializer(BaseModel):
    amount: int
    max_quotas_allowed: int
