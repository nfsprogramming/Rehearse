from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import routers from new structure
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

# from api.interview import router as interview_router
from api.premium import router as premium_router

app = FastAPI(title="AI Smart Interview Coach API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# app.include_router(interview_router, prefix="/interview", tags=["Interview"])
app.include_router(premium_router, prefix="/premium", tags=["Premium"])

@app.get("/")
def read_root():
    return {"message": "Welcome to AI Smart Interview Coach API v2.0", "status": "online"}
