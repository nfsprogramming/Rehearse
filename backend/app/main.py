from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Import routers from new structure
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from api.interview import router as interview_router
from api.auth import router as auth_router
from api.premium import router as premium_router
from api.admin import router as admin_router
from app.security import RateLimitMiddleware, SecurityHeadersMiddleware

app = FastAPI(
    title="AI Smart Interview Coach API",
    version="2.0",
    docs_url=None if os.getenv("ENV") == "production" else "/docs",
    redoc_url=None,
)

allowed_origins = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:8080,http://127.0.0.1:8080,http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if o.strip()
]

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(interview_router, prefix="/interview", tags=["Interview"])
app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(premium_router, prefix="/premium", tags=["Premium"])
app.include_router(admin_router, prefix="/admin", tags=["Admin"])

@app.get("/health")
def health_check():
    from database.db_service import db
    try:
        db.ping()
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "healthy"}

@app.get("/")
def read_root():
    return {"message": "Welcome to AI Smart Interview Coach API v2.0", "status": "online"}
