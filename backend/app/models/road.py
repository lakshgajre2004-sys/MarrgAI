from sqlalchemy import Column, Integer, BigInteger, Float, String, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from app.database import Base

class RoadSegment(Base):
    __tablename__ = "road_segments"

    id = Column(Integer, primary_key=True, index=True)
    osm_id = Column(BigInteger, nullable=False, index=True)  # NOT unique: OSMnx splits ways into multiple edges sharing the same osmid
    geometry = Column(Geometry(geometry_type="LINESTRING", srid=4326, spatial_index=True), nullable=False)
    length_m = Column(Float, nullable=False)
    road_type = Column(String(50), nullable=False)  # primary, secondary, residential, service, motorway, etc.
    name = Column(String(200), nullable=True)
    speed_limit_kmh = Column(Integer, default=40, nullable=False)
    pothole_score = Column(Float, default=1.0, nullable=False)  # 1.0 to 5.0, updated by ML
    back_comfort_score = Column(Integer, default=100, nullable=False)  # 0 to 100
    last_ml_update = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    # Relationship to traffic readings
    traffic_readings = relationship("TrafficReading", back_populates="segment", cascade="all, delete-orphan")


class TrafficReading(Base):
    __tablename__ = "traffic_readings"

    id = Column(Integer, primary_key=True, index=True)
    segment_id = Column(Integer, ForeignKey("road_segments.id", ondelete="CASCADE"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    speed_kmh = Column(Float, nullable=False)
    congestion_level = Column(String(20), nullable=False)  # Low / Medium / High
    source = Column(String(50), nullable=False)  # historical / live / predicted
    weather = Column(String(50), nullable=False)  # sunny, rainy, cloudy, etc.

    segment = relationship("RoadSegment", back_populates="traffic_readings")

# BTree compound index on segment_id + timestamp in traffic_readings
Index("idx_segment_timestamp", TrafficReading.segment_id, TrafficReading.timestamp)
