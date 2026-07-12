from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.csv_jobs import router as csv_jobs_router


app = FastAPI(
    title="Multi Email Generator API",
    version="3.0.0",
    description="Professional backend API for Gmail OAuth bulk email generator.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "Multi Email Generator API is running",
        "health_check": "/api/health",
        "docs": "/docs",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Multi Email Generator API",
        "version": "3.0.0",
    }


app.include_router(csv_jobs_router)