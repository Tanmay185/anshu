"""SENTINEL – Predictive Defence Logistics Management System (FastAPI Backend)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.auth_routes import router as auth_router
from routes.inventory_routes import router as inventory_router
from routes.operations_routes import router as operations_router
from services.store import load_db

app = FastAPI(
    title="SENTINEL Predictive Defence Logistics API",
    description=(
        "Simulated demonstration API for AI/ML demand forecasting, inventory control, "
        "fictional GIS logistics monitoring, IoT warehouse telemetry, and predictive alerts."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(inventory_router)
app.include_router(operations_router)


@app.on_event("startup")
def ensure_seed_data():
    load_db()


@app.get("/api/health")
def health_check():
    return {
        "status": "operational",
        "system": "SENTINEL",
        "mode": "synthetic-demonstration",
    }
