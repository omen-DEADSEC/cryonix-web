"""Cryonix model service: serves the lake-segmentation and flood models to the Django backend."""

from fastapi import FastAPI

from app.routers import health

app = FastAPI(
    title="Cryonix Model Service",
    version="0.1.0",
    description="Model serving for Cryonix. Called by the Django backend, not by browsers.",
)

app.include_router(health.router)
# Add prediction routers here, e.g. app.include_router(lakes.router, prefix="/lakes")
