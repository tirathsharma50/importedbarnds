# Imported Brands API & Management Dashboard (MVP)

A Python & FastAPI platform for managing products and categories, connecting to MariaDB/MySQL on port 3309, equipped with interactive Swagger API documentation and an admin dashboard.

---

## 🚀 Key Features

- **Categories Listing & Management API**: Full CRUD with slug auto-generation, search, product counts, and active filtering.
- **Products Listing & Management API**: Full CRUD with SKU uniqueness, price & inventory stock tracking, category relation, and search/filter.
- **Role-Based Access Control (RBAC)**:
  - Role: `super_admin`
  - OAuth2 Bearer token generation and JWT validation.
  - Super admin role protects all mutation endpoints (`POST`, `PUT`, `DELETE`).
- **Interactive Swagger Documentation**:
  - Live Swagger UI at `/docs` with built-in OAuth2 "Authorize" functionality.
  - Interactive ReDoc available at `/redoc`.
- **MVP Web Admin Dashboard**:
  - Responsive, modern Tailwind CSS dashboard at `/dashboard` (and `/`).
  - Real-time catalog metrics (total items, inventory value, stock warnings).
  - Search and filter products & categories.
  - Add / Edit / Delete modals with instant UI updates.
  - Built-in Super Admin auth persistence.

---

## 🗄 Database Configuration

| Setting | Value |
|---|---|
| **Host** | `127.0.0.1` |
| **Port** | `3309` |
| **Database** | `myfirstcollection` |
| **User** | `root` |
| **Password** | *(empty)* |
| **Driver** | `mysql+pymysql` |

---

## 🔑 Default Super Admin Credentials

| Field | Value |
|---|---|
| **Role** | `super_admin` |
| **Username** | `superadmin` |
| **Password** | `SuperAdmin@2026` |
| **Email** | `superadmin@importedbrands.local` |

---

## 📦 Quick Start

### 1. Start Application
```bash
./start.sh
```
Or directly:
```bash
./venv/bin/python run.py
```

### 2. Access Links
- **Admin Dashboard**: [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard)
- **Interactive Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc Documentation**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 📡 API Reference

### 1. Categories APIs
- `GET /api/v1/categories` — List all categories (query params: `search`, `is_active`, `page`, `limit`).
- `GET /api/v1/categories/{id}` — Get single category details with product count.
- `POST /api/v1/categories` — Create new category (*Requires `super_admin` token*).
- `PUT /api/v1/categories/{id}` — Update category (*Requires `super_admin` token*).
- `DELETE /api/v1/categories/{id}` — Delete category (*Requires `super_admin` token*).

### 2. Products APIs
- `GET /api/v1/products` — List products (query params: `category_id`, `search`, `min_price`, `max_price`, `in_stock`, `sort_by`, `page`, `limit`).
- `GET /api/v1/products/{id}` — Get single product details including its category.
- `POST /api/v1/products` — Create new product (*Requires `super_admin` token*).
- `PUT /api/v1/products/{id}` — Update product details (*Requires `super_admin` token*).
- `DELETE /api/v1/products/{id}` — Delete product (*Requires `super_admin` token*).

### 3. Authentication APIs
- `POST /api/v1/auth/token` — OAuth2 password flow endpoint used by Swagger UI.
- `POST /api/v1/auth/login` — JSON login endpoint returning access token.
- `GET /api/v1/auth/me` — Return current logged-in user and role.
- `POST /api/v1/auth/create-admin` — Register additional admins (*Requires `super_admin` token*).

### 4. Dashboard Stats API
- `GET /api/v1/dashboard/stats` — High-level analytics (totals, valuation, stock status).

---

## 🧪 Testing

Run automated tests:
```bash
PYTHONPATH=. ./venv/bin/pytest -v tests/test_api.py
```
