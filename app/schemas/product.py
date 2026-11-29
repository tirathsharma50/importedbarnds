from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict
from app.schemas.category import CategoryResponse

class ProductBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150, description="Product title / name")
    sku: str = Field(..., min_length=2, max_length=64, description="Stock Keeping Unit / Product Code")
    description: Optional[str] = Field(None, description="Detailed product description")
    price: Decimal = Field(..., ge=0, description="Unit price of product")
    stock_quantity: int = Field(0, ge=0, description="Available stock quantity")
    category_id: int = Field(..., description="Foreign key reference to Category ID")
    is_active: bool = Field(True, description="Whether the product is active")
    image_url: Optional[str] = Field(None, max_length=255, description="Image URL of product")

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    sku: Optional[str] = Field(None, min_length=2, max_length=64)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, ge=0)
    stock_quantity: Optional[int] = Field(None, ge=0)
    category_id: Optional[int] = None
    is_active: Optional[bool] = None
    image_url: Optional[str] = None

class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ProductDetailResponse(ProductResponse):
    category: Optional[CategoryResponse] = None

    model_config = ConfigDict(from_attributes=True)

class ProductListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[ProductDetailResponse]
