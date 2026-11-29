from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

class CategoryBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, description="Category name")
    slug: Optional[str] = Field(None, max_length=120, description="URL-friendly slug (auto-generated if empty)")
    description: Optional[str] = Field(None, description="Optional description of the category")
    is_active: bool = Field(True, description="Whether the category is active")

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    slug: Optional[str] = Field(None, max_length=120)
    description: Optional[str] = None
    is_active: Optional[bool] = None

class CategoryResponse(CategoryBase):
    id: int
    slug: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CategoryWithCountResponse(CategoryResponse):
    product_count: int = 0

    model_config = ConfigDict(from_attributes=True)

class CategoryListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[CategoryWithCountResponse]
