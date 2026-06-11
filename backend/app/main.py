import os
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import SessionLocal, engine, Base
from app.routers import route, hazard, predict
from app.routers.route import graph_service

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Schema check (fast) ────────────────────────────────────────────
    print("[Startup] Verifying database schema...")
    try:
        from app.models.road import RoadSegment, TrafficReading
        from app.models.hazard import Pothole, ConstructionZone
        from app.models.log import RouteLog
        with engine.connect() as conn:
            Base.metadata.create_all(bind=engine)
        print("[Startup] Schema OK.")
    except Exception as e:
        print(f"[Startup] Schema warning: {e}")

    # ── Graph initialisation (non-blocking) ───────────────────────────
    # initialize_graph() just counts segments and optionally kicks off
    # a background pickle pre-load. It returns in milliseconds.
    print("[Startup] Registering graph service (non-blocking)...")
    db = SessionLocal()
    try:
        graph_service.initialize_graph(db)
        print("[Startup] Graph service registered. Routes available immediately.")
    except Exception as e:
        print(f"[Startup] Graph service warning: {e}")
    finally:
        db.close()

    yield
    print("[Shutdown] SmartRoute backend shutting down.")

app = FastAPI(
    title="SmartRoute Bengaluru API",
    description="Congestion, pothole, and construction-aware routing system for Bengaluru.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
cors_origins_str = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173")
cors_origins = [origin.strip() for origin in cors_origins_str.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(route.router, prefix="/api")
app.include_router(hazard.router, prefix="/api")
app.include_router(predict.router, prefix="/api")

@app.get("/")
def read_root():
    return {
        "status": "online",
        "app": "SmartRoute Bengaluru API",
        "version": "1.0.0"
    }
