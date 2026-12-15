from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, auth, chat, departments, documents
from app.config import get_settings
from app.database import check_db_connection

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Z-Brain AI-Powered Business Knowledge Assistant API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(departments.router)
app.include_router(admin.router)


@app.get("/health")
def health_check():
    db_ok = check_db_connection()
    return {"status": "ok", "database": "connected" if db_ok else "error"}
