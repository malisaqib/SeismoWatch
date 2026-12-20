from typing import Annotated, Literal

from pydantic import BaseModel, Field

ProductCategory = Literal[
    "Food", "Medicine", "Shelter", "WASH", "Non-Food Item", "Equipment"
]
ProductName = Annotated[str, Field(min_length=1, max_length=200)]
UnitOfMeasure = Annotated[str, Field(min_length=1, max_length=50)]


class ProductInput(BaseModel):
    product_name: ProductName
    category: ProductCategory
    unit_of_measure: UnitOfMeasure
    redistribution_interval_days: int = Field(default=0, ge=0)


class ProductChanges(BaseModel):
    product_name: ProductName | None = None
    category: ProductCategory | None = None
    unit_of_measure: UnitOfMeasure | None = None
    redistribution_interval_days: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class Product(BaseModel):
    product_id: int
    product_name: str
    category: ProductCategory
    unit_of_measure: str
    redistribution_interval_days: int
    is_active: bool
