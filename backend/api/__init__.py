"""API package exporting registered FastAPI routers."""

from api.podcast_routes import router as podcast_router

__all__ = ["podcast_router"]
