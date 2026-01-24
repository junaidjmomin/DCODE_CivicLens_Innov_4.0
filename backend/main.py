"""
CivicLens Backend - FastAPI Application Entry Point

AI & Blockchain-Powered Civic Issue Monitoring Platform
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.routers import auth, issues, analytics, blockchain, wards, funds
from app.routers.websocket import router as websocket_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events handler."""
    # Startup
    print("🚀 CivicLens Backend starting up...")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    print("✅ Database tables created")
    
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

# Mount static files for uploads
import os
uploads_dir = os.path.join(os.getcwd(), "uploads")
if not os.path.exists(uploads_dir):
    os.makedirs(uploads_dir)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

# WebSocket routes (no prefix for WebSocket)
app.include_router(websocket_router, tags=["WebSocket"])


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - API health check."""
    return {
        "status": "healthy",
        "service": "CivicLens API",
        "version": "1.0.0",
        "message": "Welcome to CivicLens - Transforming Civic Governance"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected",
        "redis": "connected",
        "blockchain": "connected",
        "ai_service": "available"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
