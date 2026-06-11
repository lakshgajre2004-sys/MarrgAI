from sqlalchemy import Column, Integer, String, Text, DateTime, Date, Boolean, Float, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.hybrid import hybrid_property
from datetime import date as dt_date
from geoalchemy2 import Geometry
from app.database import Base

class Pothole(Base):
    __tablename__ = "potholes"

    id = Column(Integer, primary_key=True, index=True)
    location = Column(Geometry(geometry_type="POINT", srid=4326, spatial_index=True), nullable=False)
    severity = Column(Integer, nullable=False)  # 1 to 5
    description = Column(Text, nullable=True)
    photo_url = Column(Text, nullable=True)
    reported_by = Column(String(100), default="anonymous", nullable=False)
    reported_at = Column(DateTime, server_default=func.now())
    verified = Column(Boolean, default=False, nullable=False)
    verified_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    affected_segment_id = Column(Integer, ForeignKey("road_segments.id", ondelete="SET NULL"), nullable=True)

# BTree index on severity + is_active in potholes
Index("idx_pothole_severity_active", Pothole.severity, Pothole.is_active)


class ConstructionZone(Base):
    __tablename__ = "construction_zones"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    location = Column(Geometry(geometry_type="POINT", srid=4326, spatial_index=True), nullable=False)
    affected_segment_ids = Column(ARRAY(Integer), nullable=True)
    radius_m = Column(Float, default=200.0, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    severity = Column(String(50), nullable=False)  # minor / major / road_closed
    description = Column(Text, nullable=False)
    
    # Store physically to support index, but sync on query
    _is_active = Column("is_active", Boolean, default=True, nullable=False)

    @hybrid_property
    def is_active(self):
        today = dt_date.today()
        return (self.start_date <= today) & (today <= self.end_date)
        
    @is_active.setter
    def is_active(self, value):
        self._is_active = value

    created_at = Column(DateTime, server_default=func.now())

# BTree index on is_active + end_date in construction_zones
Index("idx_construction_active_end", ConstructionZone._is_active, ConstructionZone.end_date)
