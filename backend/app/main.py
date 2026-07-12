from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import AgentPayloadLimitMiddleware, SecurityHeadersMiddleware
from app.core.rate_limit import rate_limit_agent, rate_limit_api
from app.agent_api.management_router import router as agent_mgmt_router
from app.agent_api.router import router as agent_router
from app.modules.auth.router import router as auth_router
from app.modules.admin.router import router as admin_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.discovery.router import router as discovery_router
from app.modules.policy.router import router as policy_router
from app.modules.notifications.router import router as notifications_router
from app.modules.ropa.router import router as ropa_router
from app.modules.privacy_ops.router import router as privacy_ops_router
from app.modules.security_events.router import router as security_events_router


def create_app() -> FastAPI:
    settings = get_settings()

    setup_logging(debug=settings.DEBUG)

    app = FastAPI(
        title="Himaya API",
        docs_url="/docs" if settings.is_dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.is_dev else None,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(AgentPayloadLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_exception_handlers(app)

    app.include_router(auth_router)
    app.include_router(admin_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(agent_mgmt_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(agent_router, dependencies=[Depends(rate_limit_agent)])
    app.include_router(dashboard_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(discovery_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(notifications_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(policy_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(ropa_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(privacy_ops_router, dependencies=[Depends(rate_limit_api)])
    app.include_router(security_events_router, dependencies=[Depends(rate_limit_api)])

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
