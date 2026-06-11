from datetime import datetime
from sqlalchemy import func
from sqlalchemy.orm import Session
from shapely.geometry import Point
from shapely.wkb import loads
from app.models.hazard import Pothole, ConstructionZone
from app.models.road import RoadSegment

class HazardService:
    def get_potholes_in_bounds(self, db: Session, bounds_str: str = None) -> list:
        """
        Retrieves potholes inside the bounding box coordinates (lat1,lng1,lat2,lng2).
        """
        query = db.query(Pothole)
        
        if bounds_str:
            try:
                lat1, lng1, lat2, lng2 = map(float, bounds_str.split(","))
                # Ensure coordinates are in correct order for ST_MakeEnvelope:
                # ST_MakeEnvelope(xmin, ymin, xmax, ymax, srid)
                # x = longitude, y = latitude
                xmin, xmax = min(lng1, lng2), max(lng1, lng2)
                ymin, ymax = min(lat1, lat2), max(lat1, lat2)
                
                query = query.filter(
                    func.ST_Within(
                        Pothole.location,
                        func.ST_MakeEnvelope(xmin, ymin, xmax, ymax, 4326)
                    )
                )
            except Exception as e:
                print(f"Error parsing bounds for potholes: {e}")
                
        potholes = query.all()
        result = []
        for p in potholes:
            # Parse PostGIS geometry Point to lat/lng
            point = loads(bytes(p.location.data))
            result.append({
                "id": p.id,
                "lat": point.y,
                "lng": point.x,
                "severity": p.severity,
                "description": p.description,
                "photo_url": p.photo_url,
                "reported_by": p.reported_by,
                "reported_at": p.reported_at.isoformat() if p.reported_at else None,
                "verified": p.verified,
                "verified_at": p.verified_at.isoformat() if p.verified_at else None
            })
        return result

    def get_active_hazards_in_bounds(self, db: Session, bounds_str: str = None) -> dict:
        """
        Retrieves all active construction zones and potholes in the bounding box.
        """
        potholes = self.get_potholes_in_bounds(db, bounds_str)
        
        # Get active construction zones
        now = datetime.utcnow()
        query = db.query(ConstructionZone).filter(ConstructionZone.is_active == True)
        
        if bounds_str:
            try:
                lat1, lng1, lat2, lng2 = map(float, bounds_str.split(","))
                xmin, xmax = min(lng1, lng2), max(lng1, lng2)
                ymin, ymax = min(lat1, lat2), max(lat1, lat2)
                
                query = query.filter(
                    func.ST_Within(
                        ConstructionZone.location,
                        func.ST_MakeEnvelope(xmin, ymin, xmax, ymax, 4326)
                    )
                )
            except Exception as e:
                print(f"Error parsing bounds for construction zones: {e}")
                
        construction_zones = query.all()
        const_result = []
        for cz in construction_zones:
            point = loads(bytes(cz.location.data))
            const_result.append({
                "id": cz.id,
                "name": cz.name,
                "lat": point.y,
                "lng": point.x,
                "radius_m": cz.radius_m,
                "start_date": cz.start_date.isoformat(),
                "end_date": cz.end_date.isoformat(),
                "severity": cz.severity,
                "description": cz.description,
                "affected_segment_ids": cz.affected_segment_ids,
                "is_active": cz.is_active
            })
            
        return {
            "potholes": potholes,
            "construction_zones": const_result
        }

    def report_pothole(self, db: Session, lat: float, lng: float, severity: int, description: str, photo_url: str, reported_by: str) -> Pothole:
        """
        Inserts a new pothole report into the database.
        """
        pothole = Pothole(
            location=f"SRID=4326;POINT({lng} {lat})",
            severity=severity,
            description=description,
            photo_url=photo_url,
            reported_by=reported_by or "Citizen Report",
            verified=False
        )
        db.add(pothole)
        db.commit()
        db.refresh(pothole)
        return pothole

    def create_construction_zone(self, db: Session, name: str, lat: float, lng: float, radius_m: float, start_date: datetime, end_date: datetime, severity: str, description: str) -> ConstructionZone:
        """
        Inserts a new construction zone. Finds nearby road segments within the radius to populate affected_segment_ids.
        """
        # Create PostGIS point
        point_wkt = f"SRID=4326;POINT({lng} {lat})"
        
        # Find affected segments within radius_m of construction center
        # ST_DWithin works with degrees unless cast to geography.
        # For simplicity, 1 meter is approx 0.000009 degrees.
        deg_radius = radius_m * 0.000009
        
        # Query road segments intersecting buffer
        affected_segs = db.query(RoadSegment.id).filter(
            func.ST_DWithin(RoadSegment.geometry, func.ST_GeomFromText(point_wkt), deg_radius)
        ).all()
        
        affected_ids = [seg[0] for seg in affected_segs]

        start_date_val = start_date.date() if hasattr(start_date, 'date') else start_date
        end_date_val = end_date.date() if hasattr(end_date, 'date') else end_date

        cz = ConstructionZone(
            name=name,
            location=point_wkt,
            radius_m=radius_m,
            affected_segment_ids=affected_ids,
            start_date=start_date_val,
            end_date=end_date_val,
            severity=severity,
            description=description,
            is_active=True
        )
        db.add(cz)
        db.commit()
        db.refresh(cz)
        return cz

    def verify_pothole(self, db: Session, pothole_id: int) -> Pothole:
        """
        Marks a pothole report as verified.
        """
        pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()
        if pothole:
            pothole.verified = True
            pothole.verified_at = datetime.utcnow()
            db.commit()
            db.refresh(pothole)
        return pothole
