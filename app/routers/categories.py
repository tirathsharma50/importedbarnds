from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.category import Category
from app.models.product import Product
from app.models.user import User
from app.schemas.category import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryWithCountResponse,
    CategoryListResponse
)
from app.dependencies import require_super_admin
from app.utils import slugify

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.get(
    "",
    response_model=CategoryListResponse,
    summary="List all categories with product counts"
)
def list_categories(
    search: Optional[str] = Query(None, description="Search by category name or description"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db)
):
    """
    Get paginated listing of categories with product counts and optional search/filter.
    Publicly accessible or testable via Swagger.
    """
    query = db.query(
        Category,
        func.count(Product.id).label("product_count")
    ).outerjoin(Product, Category.id == Product.category_id).group_by(Category.id)

    if search:
        search_filter = f"%{search.strip()}%"
        query = query.filter(
            (Category.name.ilike(search_filter)) | (Category.description.ilike(search_filter))
        )

    if is_active is not None:
        query = query.filter(Category.is_active == is_active)

    total = query.count()
    offset = (page - 1) * limit
    results = query.order_by(Category.name.asc()).offset(offset).limit(limit).all()

    items = []
    for cat, prod_count in results:
        items.append(
            CategoryWithCountResponse(
                id=cat.id,
                name=cat.name,
                slug=cat.slug,
                description=cat.description,
                is_active=cat.is_active,
                created_at=cat.created_at,
                updated_at=cat.updated_at,
                product_count=prod_count
            )
        )

    return CategoryListResponse(
        total=total,
        page=page,
        limit=limit,
        items=items
    )

@router.get(
    "/{category_id}",
    response_model=CategoryWithCountResponse,
    summary="Get single category by ID"
)
def get_category(category_id: int, db: Session = Depends(get_db)):
    """Retrieve details of a single category by its primary key ID."""
    result = db.query(
        Category,
        func.count(Product.id).label("product_count")
    ).outerjoin(Product, Category.id == Product.category_id).filter(
        Category.id == category_id
    ).group_by(Category.id).first()

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID {category_id} not found"
        )

    cat, prod_count = result
    return CategoryWithCountResponse(
        id=cat.id,
        name=cat.name,
        slug=cat.slug,
        description=cat.description,
        is_active=cat.is_active,
        created_at=cat.created_at,
        updated_at=cat.updated_at,
        product_count=prod_count
    )

@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create category (Super Admin Only)"
)
def create_category(
    category_in: CategoryCreate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Create a new product category.
    Auto-generates a clean slug if not specified.
    Requires Super Admin authorization.
    """
    # Check if category name already exists
    if db.query(Category).filter(Category.name == category_in.name.strip()).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category '{category_in.name}' already exists"
        )

    # Determine slug
    slug = slugify(category_in.slug.strip()) if category_in.slug else slugify(category_in.name)

    # Ensure slug uniqueness
    base_slug = slug
    counter = 1
    while db.query(Category).filter(Category.slug == slug).first():
        slug = f"{base_slug}-{counter}"
        counter += 1

    category = Category(
        name=category_in.name.strip(),
        slug=slug,
        description=category_in.description.strip() if category_in.description else None,
        is_active=category_in.is_active
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category

@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Update category (Super Admin Only)"
)
def update_category(
    category_id: int,
    category_in: CategoryUpdate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Update existing category details. Requires Super Admin authorization."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID {category_id} not found"
        )

    if category_in.name is not None:
        name_str = category_in.name.strip()
        existing = db.query(Category).filter(Category.name == name_str, Category.id != category_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Another category with name '{name_str}' already exists"
            )
        category.name = name_str

    if category_in.slug is not None:
        slug_str = slugify(category_in.slug.strip())
        existing = db.query(Category).filter(Category.slug == slug_str, Category.id != category_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Another category with slug '{slug_str}' already exists"
            )
        category.slug = slug_str

    if category_in.description is not None:
        category.description = category_in.description.strip() if category_in.description else None

    if category_in.is_active is not None:
        category.is_active = category_in.is_active

    db.commit()
    db.refresh(category)
    return category

@router.delete(
    "/{category_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete category (Super Admin Only)"
)
def delete_category(
    category_id: int,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Deletes a category and its associated products.
    Requires Super Admin authorization.
    """
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID {category_id} not found"
        )

    db.delete(category)
    db.commit()
    return {"message": f"Category '{category.name}' (ID: {category_id}) and associated products deleted successfully"}
