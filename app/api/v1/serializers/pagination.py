from pydantic import BaseModel, Field


class InfoPagination(BaseModel):
    totalRecords: int = Field(
        None,
        example=2,
        description="Total number of records")
    totalPages: int = Field(
        None,
        example=1,
        description="Total number of pages")
    perPage: int = Field(
        None,
        example=3,
        description="Number of records per page")
    pageNumber: int = Field(
        None,
        example=3,
        description="Page number")
