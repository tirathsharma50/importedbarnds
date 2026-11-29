from decimal import Decimal
from sqlalchemy.orm import Session
from app.config import settings
from app.models.user import User, RoleEnum
from app.models.category import Category
from app.models.product import Product
from app.security import get_password_hash

def seed_super_admin(db: Session) -> User:
    """Ensure the default super admin exists."""
    admin = db.query(User).filter(
        (User.username == settings.SUPER_ADMIN_USERNAME) |
        (User.email == settings.SUPER_ADMIN_EMAIL)
    ).first()

    if not admin:
        admin = User(
            username=settings.SUPER_ADMIN_USERNAME,
            email=settings.SUPER_ADMIN_EMAIL,
            full_name=settings.SUPER_ADMIN_FULL_NAME,
            hashed_password=get_password_hash(settings.SUPER_ADMIN_PASSWORD),
            role=RoleEnum.SUPER_ADMIN,
            is_active=True
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        print(f"[SEED] Created default Super Admin: '{admin.username}'")
    else:
        # Guarantee role is super_admin
        if admin.role != RoleEnum.SUPER_ADMIN:
            admin.role = RoleEnum.SUPER_ADMIN
            db.commit()
    return admin

def seed_sample_data(db: Session):
    """Seed initial categories and products if tables are empty."""
    if db.query(Category).count() > 0:
        return

    print("[SEED] Seeding starter categories and products for API & Dashboard testing...")

    sample_categories = [
        {
            "name": "Imported Swiss Chocolates",
            "slug": "imported-swiss-chocolates",
            "description": "Premium European artisan chocolates, truffles, and confectionery.",
            "is_active": True
        },
        {
            "name": "Artisan Coffee & Beans",
            "slug": "artisan-coffee-beans",
            "description": "Single-origin Arabica roast beans and espresso capsules.",
            "is_active": True
        },
        {
            "name": "Luxury Perfumes & Scents",
            "slug": "luxury-perfumes-scents",
            "description": "Designer French and Italian niche fragrances.",
            "is_active": True
        },
        {
            "name": "Smart Consumer Electronics",
            "slug": "smart-consumer-electronics",
            "description": "High-grade audio gear, noise-canceling headphones, and gadgets.",
            "is_active": True
        },
        {
            "name": "Organic Gourmet Teas",
            "slug": "organic-gourmet-teas",
            "description": "First-flush Darjeeling, ceremonial Japanese matcha, and herbal infusions.",
            "is_active": True
        }
    ]

    category_map = {}
    for cat_data in sample_categories:
        cat = Category(**cat_data)
        db.add(cat)
        db.flush()
        category_map[cat.slug] = cat.id

    sample_products = [
        {
            "name": "Lindt Excellence 85% Cocoa Dark Chocolate 100g",
            "sku": "CHOC-LINDT-85",
            "description": "Rich full-bodied dark chocolate from Switzerland with balanced notes of vanilla and roasted beans.",
            "price": Decimal("7.99"),
            "stock_quantity": 85,
            "category_id": category_map["imported-swiss-chocolates"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1549007994-cb92caebd54b?w=400&q=80"
        },
        {
            "name": "Godiva Gold Ballotin Pralines Assortment 250g",
            "sku": "CHOC-GODIVA-250",
            "description": "Belgian chocolate gift box with 19 gourmet milk, dark, and white chocolate pralines.",
            "price": Decimal("29.50"),
            "stock_quantity": 42,
            "category_id": category_map["imported-swiss-chocolates"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1582293041079-7814c2f12063?w=400&q=80"
        },
        {
            "name": "Illy Classico Espresso Whole Bean Coffee 250g",
            "sku": "COFF-ILLY-250",
            "description": "100% Arabica medium roast coffee beans from Trieste, Italy, packed under pressure.",
            "price": Decimal("14.20"),
            "stock_quantity": 60,
            "category_id": category_map["artisan-coffee-beans"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?w=400&q=80"
        },
        {
            "name": "Lavazza Super Crema Whole Bean Coffee 1kg",
            "sku": "COFF-LAV-1KG",
            "description": "Aromatic blend of Arabica and Robusta beans featuring hints of honey and almond.",
            "price": Decimal("24.90"),
            "stock_quantity": 35,
            "category_id": category_map["artisan-coffee-beans"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1559056199-641a0ac8b55e?w=400&q=80"
        },
        {
            "name": "Bleu de Chanel Eau de Parfum 100ml",
            "sku": "PERF-CHANEL-100",
            "description": "Woody aromatic fragrance with cedar, sandalwood, and fresh citrus accords.",
            "price": Decimal("145.00"),
            "stock_quantity": 18,
            "category_id": category_map["luxury-perfumes-scents"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1523293182086-7651a899d37f?w=400&q=80"
        },
        {
            "name": "Dior Sauvage Elixir 60ml",
            "sku": "PERF-DIOR-60",
            "description": "Ultra-concentrated perfume infused with spices, lavender, and rich ambery woods.",
            "price": Decimal("165.00"),
            "stock_quantity": 12,
            "category_id": category_map["luxury-perfumes-scents"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1594035910387-fea47794261f?w=400&q=80"
        },
        {
            "name": "Sony WH-1000XM5 Wireless Noise Canceling Headphones",
            "sku": "ELEC-SONY-XM5",
            "description": "Industry-leading noise cancellation with Auto NC Optimizer and 30-hour battery life.",
            "price": Decimal("349.99"),
            "stock_quantity": 25,
            "category_id": category_map["smart-consumer-electronics"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&q=80"
        },
        {
            "name": "Marshall Emberton II Portable Bluetooth Speaker",
            "sku": "ELEC-MARSH-EMB",
            "description": "Tough IP67 water-resistant portable speaker with 30+ hours of playtime.",
            "price": Decimal("169.99"),
            "stock_quantity": 4,
            "category_id": category_map["smart-consumer-electronics"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1545454675-3531b543be5d?w=400&q=80"
        },
        {
            "name": "Uji Kyoto Ceremonial Grade Organic Matcha 50g",
            "sku": "TEA-UJIMATCHA-50",
            "description": "First-harvest ceremonial green tea powder stone-ground in Kyoto, Japan.",
            "price": Decimal("26.50"),
            "stock_quantity": 50,
            "category_id": category_map["organic-gourmet-teas"],
            "is_active": True,
            "image_url": "https://images.unsplash.com/photo-1576092768241-dec231879fc3?w=400&q=80"
        }
    ]

    for prod_data in sample_products:
        prod = Product(**prod_data)
        db.add(prod)

    db.commit()
    print("[SEED] Successfully seeded 5 categories and 9 products!")
