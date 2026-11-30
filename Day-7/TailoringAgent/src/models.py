from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class TailoringOrder(BaseModel):
    """Pydantic hand-off from the Customer Assistant to the Order Manager."""
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    garment_type: str = Field(min_length=1)
    service: str = Field(min_length=1)
    quantity: int = Field(ge=1)
    delivery_date: str = Field(min_length=1)
    measurements: Optional[str] = None
    special_instructions: Optional[str] = None
