from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import (
    auth_router,
    reports_router,
    results_router,
    markers_router,
    ai_router,
    dashboard_router
)
from app.config import settings

app = FastAPI(
    title="LabLens API",
    description="Personal lab report vault and trend dashboard API",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(reports_router)
app.include_router(results_router)
app.include_router(markers_router)
app.include_router(ai_router)
app.include_router(dashboard_router)


@app.get("/")
def root():
    return {
        "name": "LabLens API",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "demo_mode": settings.demo_mode}
