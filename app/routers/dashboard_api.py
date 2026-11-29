from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.category import Category
from app.models.product import Product

router = APIRouter(prefix="/dashboard", tags=["Dashboard API"])

@router.get("/stats", summary="Get overall dashboard analytics & metrics")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Returns high-level statistics for the management dashboard:
    - Total & active categories
    - Total & active products
    - Out-of-stock & low-stock products count
    - Total inventory retail valuation
    - Breakdown per category
    """
    total_categories = db.query(func.count(Category.id)).scalar() or 0
    active_categories = db.query(func.count(Category.id)).filter(Category.is_active == True).scalar() or 0

    total_products = db.query(func.count(Product.id)).scalar() or 0
    active_products = db.query(func.count(Product.id)).filter(Product.is_active == True).scalar() or 0
    out_of_stock = db.query(func.count(Product.id)).filter(Product.stock_quantity == 0).scalar() or 0
    low_stock = db.query(func.count(Product.id)).filter(Product.stock_quantity > 0, Product.stock_quantity <= 5).scalar() or 0

    total_valuation = db.query(func.sum(Product.price * Product.stock_quantity)).scalar() or 0

    # Category breakdown
    cat_stats = db.query(
        Category.name,
        func.count(Product.id).label("product_count")
    ).outerjoin(Product, Category.id == Product.category_id).group_by(Category.id).order_by(func.count(Product.id).desc()).limit(6).all()

    category_breakdown = [{"name": name, "count": count} for name, count in cat_stats]

    return {
        "total_categories": total_categories,
        "active_categories": active_categories,
        "total_products": total_products,
        "active_products": active_products,
        "out_of_stock": out_of_stock,
        "low_stock": low_stock,
        "total_inventory_valuation": float(total_valuation),
        "category_breakdown": category_breakdown
    }
