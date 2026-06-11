import networkx as nx
import numpy as np
import uuid
import os
import pickle
import threading
import time
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text
from shapely.wkb import loads

from app.models.road import RoadSegment
from app.models.hazard import Pothole, ConstructionZone
from app.models.log import RouteLog
from app.utils.graph_utils import build_graph_from_db, find_nearest_node_db
from app.utils.dijkstra import find_routes_dijkstra

# Path to the on-disk graph pickle cache
GRAPH_CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "cache", "bengaluru_graph.pkl")
GRAPH_CACHE_FILE = os.path.normpath(GRAPH_CACHE_FILE)


class GraphService:
    def __init__(self):
        self.G = None               # Full in-memory NetworkX graph (None until loaded)
        self._lock = threading.Lock()
        self._building = False      # True while the graph is being built/loaded

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def initialize_graph(self, db: Session):
        """
        Lightweight startup hook — completes in milliseconds.

        • Checks DB segment count (quick COUNT query).
        • If a pickle cache already exists, starts loading it in a background
          daemon thread so the first route request hits a warm graph.
        • If no pickle exists the full graph is built on the first route request.
        """
        existing_count = db.query(RoadSegment).count()
        if existing_count == 0:
            print("[GraphService] WARNING: road_segments table is empty. Run osm_loader first.")
            return

        print(f"[GraphService] DB has {existing_count:,} road segments.")

        if os.path.exists(GRAPH_CACHE_FILE):
            print(f"[GraphService] Pickle cache found at {GRAPH_CACHE_FILE}. Pre-warming in background thread...")
            t = threading.Thread(target=self._background_load, daemon=True)
            t.start()
        else:
            print("[GraphService] No pickle cache yet. Graph will build on first route request and be cached for future startups.")

    def find_routes(self, db: Session, origin: dict, destination: dict,
                    mode: str, departure_time: str = None) -> dict:
        """
        Main route planning engine.
        Calls _ensure_graph_loaded() which is a no-op if graph is in memory.
        Falls back to a bounding-box subgraph if the full graph isn't ready yet.
        """
        t0 = time.time()

        # Try full graph; fall back to spatial subgraph if still loading
        if not self._is_graph_ready():
            print("[GraphService] Full graph not ready — serving request from spatial subgraph.")
            return self._route_from_subgraph(db, origin, destination, mode)

        orig_lat, orig_lng = origin["lat"], origin["lng"]
        dest_lat, dest_lng = destination["lat"], destination["lng"]

        orig_node = find_nearest_node_db(db, orig_lat, orig_lng, self.G)
        dest_node = find_nearest_node_db(db, dest_lat, dest_lng, self.G)

        if not orig_node or not dest_node:
            print(f"[GraphService] Could not snap coordinates to graph nodes.")
            return {"routes": []}

        traffic_lookup, pothole_lookup, construction_lookup = self._get_lookups(db)

        merged_traffic = {}
        merged_pothole = {}
        for u, v, k, data in self.G.edges(keys=True, data=True):
            seg_id = data["id"]
            merged_traffic[seg_id] = traffic_lookup.get(seg_id, data.get("congestion_level", 0))
            merged_pothole[seg_id] = pothole_lookup.get(seg_id, data.get("pothole_score", 1))

        result = find_routes_dijkstra(
            G=self.G, db=db,
            source=orig_node, target=dest_node,
            mode=mode,
            traffic_lookup=merged_traffic,
            pothole_lookup=merged_pothole,
            construction_lookup=construction_lookup
        )

        elapsed = time.time() - t0
        print(f"[GraphService] Route ({mode}) found in {elapsed:.2f}s.")

        self._log_route(db, result, origin, destination, mode)
        return result

    # ------------------------------------------------------------------
    # Graph loading helpers
    # ------------------------------------------------------------------

    def _is_graph_ready(self) -> bool:
        """Returns True if the full graph is loaded. Triggers a non-blocking load if not."""
        if self.G is not None:
            return True
        # If nothing is loading yet, kick off the full build in a background thread
        if not self._building:
            t = threading.Thread(target=self._ensure_graph_loaded_bg, daemon=True)
            t.start()
        return False

    def _ensure_graph_loaded_bg(self):
        """Background thread entry: acquire lock, load graph, release."""
        with self._lock:
            if self.G is not None:
                return  # Another thread already loaded it
            self._building = True
            try:
                self._load_graph_locked()
            finally:
                self._building = False

    def _background_load(self):
        """Called at startup when pickle exists. Loads silently in background."""
        with self._lock:
            if self.G is not None:
                return
            self._building = True
            try:
                self._load_from_pickle()
            finally:
                self._building = False

    def _load_graph_locked(self):
        """
        Must be called with self._lock held.
        1. Try pickle cache → fast (seconds).
        2. Build from DB  → slower (minutes for 70K segments), then saves pickle.
        """
        if not self._load_from_pickle():
            # DB build path
            from app.database import SessionLocal
            db = SessionLocal()
            try:
                print("[GraphService] Building full graph from database (70K segments)...")
                t0 = time.time()
                self.G = build_graph_from_db(db)
                for u, v, k in self.G.edges(keys=True):
                    self.G[u][v][k].setdefault("congestion_level", 0)
                    self.G[u][v][k].setdefault("pothole_score", 1)
                elapsed = time.time() - t0
                print(f"[GraphService] Graph built in {elapsed:.1f}s: "
                      f"{self.G.number_of_nodes():,} nodes, {self.G.number_of_edges():,} edges.")
                self._save_to_pickle()
            finally:
                db.close()

    def _load_from_pickle(self) -> bool:
        """Try loading the graph from the pickle cache. Returns True on success."""
        if not os.path.exists(GRAPH_CACHE_FILE):
            return False
        try:
            t0 = time.time()
            print(f"[GraphService] Loading graph from pickle: {GRAPH_CACHE_FILE}")
            with open(GRAPH_CACHE_FILE, "rb") as f:
                self.G = pickle.load(f)
            elapsed = time.time() - t0
            print(f"[GraphService] Pickle loaded in {elapsed:.2f}s: "
                  f"{self.G.number_of_nodes():,} nodes, {self.G.number_of_edges():,} edges.")
            return True
        except Exception as e:
            print(f"[GraphService] Failed to load pickle ({e}). Will rebuild from DB.")
            self.G = None
            return False

    def _save_to_pickle(self):
        """Persist the in-memory graph to disk for fast future startups."""
        try:
            os.makedirs(os.path.dirname(GRAPH_CACHE_FILE), exist_ok=True)
            tmp_path = GRAPH_CACHE_FILE + ".tmp"
            print(f"[GraphService] Saving graph to pickle cache...")
            t0 = time.time()
            with open(tmp_path, "wb") as f:
                pickle.dump(self.G, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp_path, GRAPH_CACHE_FILE)
            elapsed = time.time() - t0
            size_mb = os.path.getsize(GRAPH_CACHE_FILE) / 1024 / 1024
            print(f"[GraphService] Pickle saved in {elapsed:.1f}s ({size_mb:.1f} MB) -> {GRAPH_CACHE_FILE}")
        except Exception as e:
            print(f"[GraphService] Could not save pickle: {e}")

    # ------------------------------------------------------------------
    # Subgraph fallback: serve a request using only DB segments in the
    # bounding box between origin and destination (+ padding).
    # Used when the full graph is still being loaded in the background.
    # ------------------------------------------------------------------

    def _route_from_subgraph(self, db: Session, origin: dict, destination: dict, mode: str) -> dict:
        """
        Build a small, spatially-filtered NetworkX graph for just this request.
        Adds 20% padding around the bounding box to allow realistic detours.
        """
        orig_lat, orig_lng = origin["lat"], origin["lng"]
        dest_lat, dest_lng = destination["lat"], destination["lng"]

        # Bounding box with 20% padding in each direction
        lat_min = min(orig_lat, dest_lat)
        lat_max = max(orig_lat, dest_lat)
        lng_min = min(orig_lng, dest_lng)
        lng_max = max(orig_lng, dest_lng)

        # Padding: 10% of span, at least 0.01 deg (~1.1km), at most 0.03 deg (~3.3km)
        lat_pad = min(max((lat_max - lat_min) * 0.10, 0.01), 0.03)
        lng_pad = min(max((lng_max - lng_min) * 0.10, 0.01), 0.03)

        lat_min -= lat_pad
        lat_max += lat_pad
        lng_min -= lng_pad
        lng_max += lng_pad

        print(f"[GraphService] Subgraph bbox: lat [{lat_min:.4f}, {lat_max:.4f}] "
              f"lng [{lng_min:.4f}, {lng_max:.4f}]")

        # PostGIS spatial query — only segments inside the bounding box
        sql = text("""
            SELECT id, osm_id, ST_AsEWKB(geometry) AS geom_wkb,
                   length_m, road_type, speed_limit_kmh
            FROM road_segments
            WHERE geometry && ST_MakeEnvelope(:lng_min, :lat_min, :lng_max, :lat_max, 4326)
        """)
        rows = db.execute(sql, {
            "lat_min": lat_min, "lat_max": lat_max,
            "lng_min": lng_min, "lng_max": lng_max
        }).fetchall()

        print(f"[GraphService] Subgraph has {len(rows):,} segments.")

        if not rows:
            return {"routes": []}

        # Build a mini NetworkX graph from the result rows
        G_sub = nx.MultiDiGraph()
        for row in rows:
            try:
                geom = loads(bytes(row.geom_wkb))
                coords = list(geom.coords)
                if len(coords) < 2:
                    continue
                start_node = (round(coords[0][1], 6), round(coords[0][0], 6))
                end_node   = (round(coords[-1][1], 6), round(coords[-1][0], 6))
                lat_lng_geom = [[round(c[1], 6), round(c[0], 6)] for c in coords]
                G_sub.add_edge(start_node, end_node,
                               id=row.id,
                               osm_id=row.osm_id,
                               length=row.length_m,
                               road_type=row.road_type,
                               speed_limit=row.speed_limit_kmh,
                               geometry=lat_lng_geom,
                               congestion_level=0,
                               pothole_score=1)
            except Exception:
                continue

        if G_sub.number_of_nodes() == 0:
            return {"routes": []}

        orig_node = find_nearest_node_db(db, orig_lat, orig_lng, G_sub)
        dest_node = find_nearest_node_db(db, dest_lat, dest_lng, G_sub)

        if not orig_node or not dest_node:
            return {"routes": []}

        traffic_lookup, pothole_lookup, construction_lookup = self._get_lookups(db)

        result = find_routes_dijkstra(
            G=G_sub, db=db,
            source=orig_node, target=dest_node,
            mode=mode,
            traffic_lookup=traffic_lookup,
            pothole_lookup=pothole_lookup,
            construction_lookup=construction_lookup
        )
        return result

    # ------------------------------------------------------------------
    # Live hazard / traffic lookups
    # ------------------------------------------------------------------

    def _get_lookups(self, db: Session):
        traffic_lookup = {}
        pothole_lookup = {}
        construction_lookup = {}

        # Active construction zones
        now_date = datetime.utcnow().date()
        try:
            active_constructions = db.query(ConstructionZone).filter(
                ConstructionZone.is_active == True,
                ConstructionZone.start_date <= now_date,
                ConstructionZone.end_date >= now_date
            ).all()
            for zone in active_constructions:
                if zone.affected_segment_ids:
                    for seg_id in zone.affected_segment_ids:
                        construction_lookup[seg_id] = True
        except Exception as e:
            print(f"[GraphService] Construction lookup error: {e}")

        # Active potholes
        try:
            potholes = db.query(Pothole).filter(Pothole.is_active == True).all()
            for p in potholes:
                if p.affected_segment_id:
                    pothole_lookup[p.affected_segment_id] = max(
                        pothole_lookup.get(p.affected_segment_id, 1), p.severity)
        except Exception as e:
            print(f"[GraphService] Pothole lookup error: {e}")

        # Latest traffic reading per segment
        try:
            rows = db.execute(text("""
                SELECT DISTINCT ON (segment_id) segment_id, congestion_level
                FROM traffic_readings
                ORDER BY segment_id, timestamp DESC
            """)).fetchall()
            cmap = {"Low": 0, "Medium": 1, "High": 2}
            for row in rows:
                traffic_lookup[row[0]] = cmap.get(row[1], 0)
        except Exception as e:
            print(f"[GraphService] Traffic lookup error: {e}")

        return traffic_lookup, pothole_lookup, construction_lookup

    # ------------------------------------------------------------------
    # Route logging
    # ------------------------------------------------------------------

    def _log_route(self, db: Session, result: dict, origin: dict, destination: dict, mode: str):
        if not result or not result.get("routes"):
            return
        try:
            primary = result["routes"][0]
            geom_coords = primary["geometry"]
            orig_lat, orig_lng = origin["lat"], origin["lng"]
            dest_lat, dest_lng = destination["lat"], destination["lng"]
            route_line = f"SRID=4326;LINESTRING({', '.join(f'{lng} {lat}' for lat, lng in geom_coords)})"
            log = RouteLog(
                session_id=uuid.uuid4(),
                origin=f"SRID=4326;POINT({orig_lng} {orig_lat})",
                destination=f"SRID=4326;POINT({dest_lng} {dest_lat})",
                mode_selected=mode,
                route_geometry=route_line,
                distance_km=primary["distance_km"],
                estimated_time=float(primary["estimated_time_min"]),
                completed_at=datetime.utcnow()
            )
            db.add(log)
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"[GraphService] Route log error: {e}")


# Global service instance (shared across all FastAPI workers)
graph_service = GraphService()
