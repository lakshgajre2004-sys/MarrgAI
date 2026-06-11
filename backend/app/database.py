import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

# Load environment variables from .env if present
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/smartroute")

# Create Engine
engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)

# Session Local factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

def get_db():
    """FastAPI database dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Create PostGIS extension if not exists
def init_spatial_db():
    """Connects to the database and verifies PostGIS is installed."""
    try:
        with engine.connect() as conn:
            # PostgreSQL requires autocommit block for CREATE EXTENSION
            conn.execution_options(isolation_level="AUTOCOMMIT")
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
            print("PostGIS extension checked/created successfully.")
    except Exception as e:
        print(f"PostGIS initialization warning (might be handled by migration): {e}")

# Trigger PostGIS check on module import
init_spatial_db()
