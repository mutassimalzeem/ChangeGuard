"""Main API v1 router."""

from fastapi import APIRouter

from app.api.v1.routes import (
    auth,
    change_orders,
    customer_pilot,
    documents,
    event_links,
    evidence,
    health,
    investigations,
    pilot,
    pilot_metrics,
    potential_changes,
    projects,
    retrieval,
    review_queue,
    risks,
    timeline,
)

api_router = APIRouter()
api_router.include_router(event_links.router)
api_router.include_router(pilot.router)
api_router.include_router(customer_pilot.router)
api_router.include_router(pilot_metrics.router)
api_router.include_router(investigations.router)
api_router.include_router(change_orders.router)
api_router.include_router(potential_changes.router)
api_router.include_router(risks.router)
api_router.include_router(review_queue.router)
api_router.include_router(timeline.router)
api_router.include_router(evidence.router)
api_router.include_router(retrieval.router)
api_router.include_router(documents.router)
api_router.include_router(auth.router, prefix="/auth")
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(projects.router, prefix="", tags=["projects"])

# Placeholder for other routers
# api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
# api_router.include_router(change_orders.router, prefix="/change-orders", tags=["change-orders"])
# api_router.include_router(approvals.router, prefix="/approvals", tags=["approvals"])
# api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
