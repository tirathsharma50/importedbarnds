import pytest
from starlette.testclient import TestClient
from app.main import app
from app.config import settings

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "myfirstcollection"
    assert data["port"] == 3309

def test_swagger_docs_accessible():
    # Verify Swagger UI endpoint is online
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger-ui" in response.text.lower() or "swagger" in response.text.lower()

    # Verify OpenAPI schema
    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    schema = openapi_resp.json()
    assert "paths" in schema
    assert "/api/v1/categories" in schema["paths"]
    assert "/api/v1/products" in schema["paths"]
    assert "/api/v1/auth/login" in schema["paths"]

def test_dashboard_page():
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "Imported Brands" in response.text
    assert "Swagger UI" in response.text

def test_super_admin_login():
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": settings.SUPER_ADMIN_USERNAME,
            "password": settings.SUPER_ADMIN_PASSWORD
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "super_admin"
    assert data["username"] == "superadmin"

def test_category_listing():
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "items" in data
    assert data["total"] >= 5
    # verify item structure
    first = data["items"][0]
    assert "id" in first
    assert "name" in first
    assert "slug" in first
    assert "product_count" in first

def test_category_search():
    response = client.get("/api/v1/categories?search=Chocolates")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any("Chocolates" in item["name"] for item in data["items"])

def test_product_listing():
    response = client.get("/api/v1/products")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "items" in data
    assert data["total"] >= 9
    first = data["items"][0]
    assert "id" in first
    assert "name" in first
    assert "sku" in first
    assert "price" in first
    assert "stock_quantity" in first
    assert "category" in first

def test_product_filter_by_stock_and_search():
    response = client.get("/api/v1/products?search=Sony&in_stock=true")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert "Sony" in data["items"][0]["name"]

def test_category_and_product_crud_with_super_admin():
    # 1. Login to get token
    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "username": settings.SUPER_ADMIN_USERNAME,
            "password": settings.SUPER_ADMIN_PASSWORD
        }
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Try creating category without token (should fail 401)
    unauth_cat = client.post("/api/v1/categories", json={"name": "Test Category Auth"})
    assert unauth_cat.status_code == 401

    # 3. Create category with Super Admin token
    cat_res = client.post(
        "/api/v1/categories",
        headers=headers,
        json={
            "name": "Luxury Timepieces",
            "description": "Swiss chronographs and watches",
            "is_active": True
        }
    )
    assert cat_res.status_code == 201
    cat_data = cat_res.json()
    cat_id = cat_data["id"]
    assert cat_data["slug"] == "luxury-timepieces"

    # 4. Create product under this category
    prod_res = client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "name": "Rolex Submariner Date",
            "sku": "WATCH-ROLEX-SUB01",
            "description": "Oystersteel luxury diving watch",
            "price": 10250.00,
            "stock_quantity": 3,
            "category_id": cat_id,
            "is_active": True
        }
    )
    assert prod_res.status_code == 201
    prod_data = prod_res.json()
    prod_id = prod_data["id"]
    assert prod_data["sku"] == "WATCH-ROLEX-SUB01"

    # 5. Verify product listing now includes it
    check_prod = client.get(f"/api/v1/products/{prod_id}")
    assert check_prod.status_code == 200
    assert check_prod.json()["name"] == "Rolex Submariner Date"

    # 6. Clean up: Delete product & category
    del_prod = client.delete(f"/api/v1/products/{prod_id}", headers=headers)
    assert del_prod.status_code == 200

    del_cat = client.delete(f"/api/v1/categories/{cat_id}", headers=headers)
    assert del_cat.status_code == 200

def test_dashboard_stats():
    response = client.get("/api/v1/dashboard/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_categories" in data
    assert "total_products" in data
    assert "total_inventory_valuation" in data
    assert data["total_categories"] >= 5
    assert data["total_products"] >= 9
