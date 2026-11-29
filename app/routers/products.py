from typing import Optional
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models.product import Product
from app.models.category import Category
from app.models.user import User
from app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductDetailResponse,
    ProductListResponse
)
from app.dependencies import require_super_admin

router = APIRouter(prefix="/products", tags=["Products"])

@router.get(
    "",
    response_model=ProductListResponse,
    summary="List products with filtering and pagination"
)
def list_products(
    category_id: Optional[int] = Query(None, description="Filter by Category ID"),
    search: Optional[str] = Query(None, description="Search by product name, SKU, or description"),
    min_price: Optional[Decimal] = Query(None, ge=0, description="Minimum price filter"),
    max_price: Optional[Decimal] = Query(None, ge=0, description="Maximum price filter"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    in_stock: Optional[bool] = Query(None, description="True for stock > 0, False for out of stock"),
    sort_by: str = Query("created_desc", description="Sort: created_desc, created_asc, price_asc, price_desc, name_asc"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db)
):
    """
    List products with comprehensive filters:
    - Search text
    - Category ID
    - Price range
    - Stock status
    - Active status
    Returns product records including category details.
    """
    query = db.query(Product).options(joinedload(Product.category))

    if category_id is not None:
        query = query.filter(Product.category_id == category_id)

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (Product.name.ilike(pattern)) |
            (Product.sku.ilike(pattern)) |
            (Product.description.ilike(pattern))
        )

    if min_price is not None:
        query = query.filter(Product.price >= min_price)

    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    if is_active is not None:
        query = query.filter(Product.is_active == is_active)

    if in_stock is True:
        query = query.filter(Product.stock_quantity > 0)
    elif in_stock is False:
        query = query.filter(Product.stock_quantity == 0)

    # Sorting
    if sort_by == "created_asc":
        query = query.order_by(Product.created_at.asc())
    elif sort_by == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort_by == "price_desc":
        query = query.order_by(Product.price.desc())
    elif sort_by == "name_asc":
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())

    total = query.count()
    offset = (page - 1) * limit
    products = query.offset(offset).limit(limit).all()

    return ProductListResponse(
        total=total,
        page=page,
        limit=limit,
        items=products
    )

@router.get(
    "/{product_id}",
    response_model=ProductDetailResponse,
    summary="Get single product by ID"
)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Retrieve complete product details including category."""
    product = db.query(Product).options(joinedload(Product.category)).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found"
        )
    return product

@router.post(
    "",
    response_model=ProductDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create product (Super Admin Only)"
)
def create_product(
    product_in: ProductCreate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Create a new product.
    Requires Super Admin authorization.
    Validates category existence and SKU uniqueness.
    """
    # Verify category exists
    category = db.query(Category).filter(Category.id == product_in.category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with ID {product_in.category_id} does not exist"
        )

    # Verify SKU uniqueness
    sku_cleaned = product_in.sku.strip().upper()
    if db.query(Product).filter(Product.sku == sku_cleaned).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product SKU '{sku_cleaned}' already exists"
        )

    product = Product(
        name=product_in.name.strip(),
        sku=sku_cleaned,
        description=product_in.description.strip() if product_in.description else None,
        price=product_in.price,
        stock_quantity=product_in.stock_quantity,
        category_id=product_in.category_id,
        is_active=product_in.is_active,
        image_url=product_in.image_url.strip() if product_in.image_url else None
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@router.put(
    "/{product_id}",
    response_model=ProductDetailResponse,
    summary="Update product (Super Admin Only)"
)
def update_product(
    product_id: int,
    product_in: ProductUpdate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Update existing product details. Requires Super Admin authorization."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found"
        )

    if product_in.category_id is not None:
        category = db.query(Category).filter(Category.id == product_in.category_id).first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category ID {product_in.category_id} does not exist"
            )
        product.category_id = product_in.category_id

    if product_in.sku is not None:
        sku_clean = product_in.sku.strip().upper()
        existing = db.query(Product).filter(Product.sku == sku_clean, Product.id != product_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Another product with SKU '{sku_clean}' already exists"
            )
        product.sku = sku_clean

    if product_in.name is not None:
        product.name = product_in.name.strip()

    if product_in.description is not None:
        product.description = product_in.description.strip() if product_in.description else None

    if product_in.price is not None:
        product.price = product_in.price

    if product_in.stock_quantity is not None:
        product.stock_quantity = product_in.stock_quantity

    if product_in.is_active is not None:
        product.is_active = product_in.is_active

    if product_in.image_url is not None:
        product.image_url = product_in.image_url.strip() if product_in.image_url else None

    db.commit()
    db.refresh(product)
    return product

@router.delete(
    "/{product_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete product (Super Admin Only)"
)
def delete_product(
    product_id: int,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Delete a product. Requires Super Admin authorization."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found"
        )

    db.delete(product)
    db.commit()
    return {"message": f"Product '{product.name}' (SKU: {product.sku}) deleted successfully"}
