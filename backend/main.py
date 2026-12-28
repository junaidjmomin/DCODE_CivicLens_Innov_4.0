"""
CivicLens Backend - FastAPI Application Entry Point

AI & Blockchain-Powered Civic Issue Monitoring Platform
"""

import sys
import asyncio

# Fix for Windows Asyncio Loop causing "specified network name is no longer available" with SSL
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime

from app.core.config import settings
from app.core.database import engine, Base
from app.routers import auth, issues, analytics, blockchain, wards, funds, system_monitoring
from app.routers.websocket import router as websocket_router

# Import models to register them with Base.metadata
from app.models import User, Issue, Ward, Fund, IssueUpdate


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events handler."""
    # Startup
    print("🚀 CivicLens Backend starting up...")
    
    # Create database tables
    try:
        print(f"🔗 Connecting to database...")
        print(f"   Type: {'PostgreSQL (Cloud)' if settings.is_postgresql else 'SQLite (Local)'}")
        # Database URLs can contain credentials; log only the database type above.
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        print("✅ Database tables created successfully")
        
        # Warm up the duplicate detector
        try:
            from app.services.duplicate_detection import perceptual_hasher
            from app.core.database import async_session_maker
            print("🔥 Warming up duplicate detector...")
            await perceptual_hasher.warm_up(async_session_maker)
        except Exception as e:
            print(f"⚠️ Duplicate detector warm-up failed: {e}")

        if settings.is_sqlite:
            print("⚠️ Using SQLite fallback - data will be local only")
            print("   For shared mobile/dashboard data, configure PostgreSQL")
        else:
            print("🌐 Using PostgreSQL - mobile and dashboard will share data")
            
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("🔧 Please check your database configuration in .env file")
        # For SQLite, we can try to continue, but log the error
        if settings.is_sqlite:
            print("⚠️ Continuing with SQLite - some features may not work properly")
        else:
            print("💥 PostgreSQL connection required for production")
            raise  # Re-raise for PostgreSQL failures
    
    yield
    
    # Shutdown
    print("👋 CivicLens Backend shutting down...")
    await engine.dispose()


# Initialize FastAPI application
app = FastAPI(
    title="CivicLens API",
    description="AI & Blockchain-Powered Civic Issue Monitoring Platform API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For demo; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(issues.router, prefix="/api/v1/issues", tags=["Issues"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(blockchain.router, prefix="/api/v1/blockchain", tags=["Blockchain"])
app.include_router(wards.router, prefix="/api/v1/wards", tags=["Wards"])
app.include_router(funds.router, prefix="/api/v1/funds", tags=["Funds"])
app.include_router(system_monitoring.router, prefix="/api/v1/monitoring", tags=["System Monitoring"])

# Mount static files for uploads
import os
uploads_dir = os.path.join(os.getcwd(), "uploads")
if not os.path.exists(uploads_dir):
    os.makedirs(uploads_dir)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

# WebSocket routes (no prefix for WebSocket)
app.include_router(websocket_router, tags=["WebSocket"])


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check endpoint."""
    try:
        from app.services.system_monitoring import system_monitoring_service
        
        # Get comprehensive health status
        health_status = await system_monitoring_service.get_system_status_dashboard()
        
        return {
            "status": health_status["overall_status"],
            "database": "connected" if health_status["service_health"]["health_percentage"] > 0 else "disconnected",
            "services": health_status["service_health"]["services"],
            "performance": health_status["performance_summary"],
            "last_updated": health_status["last_updated"],
            "active_alerts": health_status["active_alerts"]["total"]
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "database": "unknown",
            "services": {},
            "last_updated": datetime.utcnow().isoformat()
        }

# Serve Dashboard Production Build
dashboard_dir = os.path.abspath(os.path.join(os.getcwd(), "..", "dashboard", "dist"))
print(f"🔍 Checking for dashboard at: {dashboard_dir}")
if os.path.exists(dashboard_dir):
    print(f"📊 Serving dashboard from {dashboard_dir}")
    app.mount("/dashboard", StaticFiles(directory=dashboard_dir, html=True), name="dashboard")

# Serve Mobile Web Production Build (Root)
frontend_dir = os.path.abspath(os.path.join(os.getcwd(), "..", "mobile-web", "dist"))
print(f"🔍 Checking for mobile-web at: {frontend_dir}")
if os.path.exists(frontend_dir):
    print(f"📱 Serving mobile-web from {frontend_dir}")
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
else:
    print("⚠️ Frontend build (dist) not found. Run 'npm run build' in mobile-web first.")
    @app.get("/")
    async def root():
        return {"message": "CivicLens API is running. Frontend build not found."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
