from app.routes.auth import router as auth_router
from app.routes.reports import router as reports_router
from app.routes.results import router as results_router
from app.routes.markers import router as markers_router
from app.routes.ai import router as ai_router
from app.routes.dashboard import router as dashboard_router

__all__ = [
    'auth_router',
    'reports_router', 
    'results_router',
    'markers_router',
    'ai_router',
    'dashboard_router'
]
