from fastapi import APIRouter

from app.api.routes import (
    auth,
    companies,
    data,
    data_deletion,
    demo,
    health,
    items,
    locations,
    login,
    private,
    users,
    utils,
)
from app.api.v1.endpoints import analytics, monitoring, tasks
from app.core.config import settings

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)  # fastapi-users authentication routes
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)
api_router.include_router(companies.router)
api_router.include_router(locations.router)
api_router.include_router(data.router)
api_router.include_router(data_deletion.router)  # Story 4.5.1: Data deletion by period
api_router.include_router(demo.router, prefix="/demo", tags=["demo"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(tasks.router, prefix="/tasks")
api_router.include_router(monitoring.router, prefix="/monitoring")


if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
