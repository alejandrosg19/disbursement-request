from pydantic import BaseModel
from sqlalchemy.sql.sqltypes import Numeric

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
