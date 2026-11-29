import uvicorn
from app.config import settings

if __name__ == "__main__":
    print(f"Starting {settings.APP_NAME} on http://127.0.0.1:8000")
    print(f"-> Interactive Swagger UI: http://127.0.0.1:8000/docs")
    print(f"-> Web Admin Dashboard:    http://127.0.0.1:8000/dashboard")
    print(f"-> Database:               {settings.DB_NAME} on port {settings.DB_PORT}")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
