"""
FastAPI application main entry point
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config.settings import settings
from app.config.logging import configure_logging
from app.config.database import init_db, close_db
from app.modules import module_registry
from app.api.auth import router as auth_router
from app.api.roles import router as roles_router
from app.api.mto_lifecycle import router as mto_lifecycle_router
from app.api.errors import register_exception_handlers
from app.middleware.auth import get_current_user_id
from app.middleware.permission_checker import require_permission_prefixes
from app.middleware.security import DemoSafetyMiddleware, LoginRateLimitMiddleware, SecurityHeadersMiddleware

# Configure logging before registering routes and starting workers.
configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting up...")
    await init_db()
    logger.info("Database initialized")
    if settings.OBJECT_STORAGE_ENABLED:
        from app.modules.platform.infrastructure.object_storage import get_object_storage

        await asyncio.to_thread(get_object_storage().ensure_bucket)
        logger.info("Object storage initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await close_db()
    logger.info("Database connections closed")


# Create FastAPI app
app = FastAPI(
    title="MTO360 API",
    description="Manufacturing to Order 360 - FastAPI Backend",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.ENABLE_DOCS else None,
    redoc_url="/redoc" if settings.ENABLE_DOCS else None,
    openapi_url="/openapi.json" if settings.ENABLE_DOCS else None,
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(LoginRateLimitMiddleware)
app.add_middleware(DemoSafetyMiddleware)
register_exception_handlers(app)

# CORS middleware
# Handle CORS_ORIGINS as string or list
cors_origins = settings.CORS_ORIGINS
if isinstance(cors_origins, str):
    cors_origins = [origin.strip() for origin in cors_origins.split(",")]
elif not isinstance(cors_origins, list):
    cors_origins = list(cors_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "MTO360 API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.get("/health/live", include_in_schema=False)
async def liveness_check():
    return {"status": "alive"}


@app.get("/health/ready", include_in_schema=False)
async def readiness_check():
    try:
        from app.config.database import engine

        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        storage_status = "disabled"
        if settings.OBJECT_STORAGE_ENABLED:
            from app.modules.platform.infrastructure.object_storage import get_object_storage

            await asyncio.to_thread(get_object_storage().ensure_bucket)
            storage_status = "reachable"
        return {"status": "ready", "database": "reachable", "object_storage": storage_status}
    except Exception:
        from fastapi import HTTPException

        raise HTTPException(status_code=503, detail="Database is not ready")


# Include authentication routes
app.include_router(auth_router)
app.include_router(roles_router)
app.include_router(mto_lifecycle_router)


def include_module_routes():
    """Include all module routers"""
    loaded_routes = []
    failed_routes = []
    
    permission_namespaces = {
        "inventory": ("inv.", "proc."),
        "sales": ("sales.",),
        "manufacturing": ("mfg.", "production."),
        "quality": ("qa.",),
        "procurement": ("proc.",),
        "notifications": ("notifications.",),
        "material-availability": ("inv.", "mfg.", "sales."),
        "production-integration": ("sales.", "mfg."),
        # Platform also hosts attachment contracts; each route performs its own
        # entity-specific check after this coarse authenticated namespace gate.
        "platform": ("platform.", "admin.organization.", "sales.", "mfg.", "qa.", "proc.", "inv."),
        "finance": ("finance.",),
    }

    for name, spec in module_registry.items():
        try:
            dependencies = [Depends(get_current_user_id)]
            if name in permission_namespaces:
                dependencies.append(
                    Depends(require_permission_prefixes(*permission_namespaces[name]))
                )
            app.include_router(spec["router"], dependencies=dependencies)
            loaded_routes.append(name)
            logger.info(f"✅ {name} module registered")
        except Exception as e:
            failed_routes.append((name, str(e)))
            logger.error(f"❌ Failed to register module {name}: {e}")
    
    if failed_routes:
        logger.warning(f"Failed routes: {[name for name, _ in failed_routes]}")
    
    return loaded_routes, failed_routes


# Include module routes
include_module_routes()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

