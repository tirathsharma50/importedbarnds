from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from app.config import settings
from app.database import engine, Base, SessionLocal
from app.seed import seed_super_admin, seed_sample_data
from app.routers import auth_router, categories_router, products_router, dashboard_api_router
from app.routers.dashboard_view import router as dashboard_view_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables if not exist and seed initial data
    print("[STARTUP] Checking and initializing database tables on port 3309...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        seed_super_admin(db)
        seed_sample_data(db)
    finally:
        db.close()
    
    print("[STARTUP] Database initialized and seeded successfully.")
    yield
    print("[SHUTDOWN] Application shutting down cleanly.")

app = FastAPI(
    title="Imported Brands API & Management Dashboard",
    description="""
## 🌟 Imported Brands MVP API Management Platform

This API platform provides complete category & product management with role-based access control (Super Admin).

### 🔑 Authentication Details:
- **Default Role:** `super_admin`
- **Username:** `superadmin`
- **Password:** `SuperAdmin@2026`

To test protected endpoints (create/update/delete) in Swagger:
1. Click the **Authorize** button (top-right of this page).
2. Enter username `superadmin` and password `SuperAdmin@2026`.
3. Click **Authorize** and you're all set!

### 📊 Web Dashboard:
- Access the visual web dashboard directly at **`/dashboard`** or **`/`**.
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    swagger_ui_parameters={
        "persistAuthorization": True,
        "displayRequestDuration": True,
        "filter": True
    }
)

# Enable CORS for flexible integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Web Dashboard (HTML views)
app.include_router(dashboard_view_router)

# Mount REST API v1 Routers
API_V1_PREFIX = "/api/v1"
app.include_router(auth_router, prefix=API_V1_PREFIX)
app.include_router(categories_router, prefix=API_V1_PREFIX)
app.include_router(products_router, prefix=API_V1_PREFIX)
app.include_router(dashboard_api_router, prefix=API_V1_PREFIX)

@app.get("/health", tags=["Health"], summary="API Health Check")
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "database": settings.DB_NAME,
        "port": settings.DB_PORT
    }
