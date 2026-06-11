from sqlalchemy import Column, Integer, String, Float, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from app.database import Base

class RouteLog(Base):
    __tablename__ = "route_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    origin = Column(Geometry(geometry_type="POINT", srid=4326, spatial_index=True), nullable=False)
    destination = Column(Geometry(geometry_type="POINT", srid=4326, spatial_index=True), nullable=False)
    mode_selected = Column(String(50), nullable=False)  # fastest / smoothest / safest
    route_geometry = Column(Geometry(geometry_type="LINESTRING", srid=4326, spatial_index=True), nullable=False)
    distance_km = Column(Float, nullable=False)
    estimated_time = Column(Float, nullable=False)  # in minutes
    requested_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)
