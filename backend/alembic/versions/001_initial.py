"""initial database schema

Revision ID: 001_initial
Revises: 
Create Date: 2026-06-10 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from geoalchemy2 import Geometry

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    # 1. Enable PostGIS extension
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")

    # 2. Create road_segments table
    op.create_table(
        'road_segments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('osm_id', sa.BigInteger(), nullable=False),
        sa.Column('geometry', Geometry(geometry_type='LINESTRING', srid=4326, from_text='ST_GeomFromEWKT', name='geometry'), nullable=False),
        sa.Column('length_m', sa.Float(), nullable=False),
        sa.Column('road_type', sa.String(length=50), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=True),
        sa.Column('speed_limit_kmh', sa.Integer(), server_default='40', nullable=False),
        sa.Column('pothole_score', sa.Float(), server_default='1.0', nullable=False),
        sa.Column('back_comfort_score', sa.Integer(), server_default='100', nullable=False),
        sa.Column('last_ml_update', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('osm_id')
    )
    op.create_index(op.f('ix_road_segments_id'), 'road_segments', ['id'], unique=False)
    op.create_index(op.f('ix_road_segments_osm_id'), 'road_segments', ['osm_id'], unique=False)
    # GIST index on road_segments geometry (IF NOT EXISTS to avoid conflict with GeoAlchemy2 auto-index)
    op.execute('CREATE INDEX IF NOT EXISTS idx_road_segments_geom ON road_segments USING GIST (geometry)')

    # 3. Create traffic_readings table
    op.create_table(
        'traffic_readings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('segment_id', sa.Integer(), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.Column('speed_kmh', sa.Float(), nullable=False),
        sa.Column('congestion_level', sa.String(length=20), nullable=False),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('weather', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['segment_id'], ['road_segments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_traffic_readings_id'), 'traffic_readings', ['id'], unique=False)
    op.create_index(op.f('ix_traffic_readings_timestamp'), 'traffic_readings', ['timestamp'], unique=False)
    # BTree compound index on segment_id + timestamp
    op.create_index('idx_segment_timestamp', 'traffic_readings', ['segment_id', 'timestamp'], unique=False)

    # 4. Create potholes table
    op.create_table(
        'potholes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('location', Geometry(geometry_type='POINT', srid=4326, from_text='ST_GeomFromEWKT', name='geometry'), nullable=False),
        sa.Column('severity', sa.Integer(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('photo_url', sa.Text(), nullable=True),
        sa.Column('reported_by', sa.String(length=100), server_default='anonymous', nullable=False),
        sa.Column('reported_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.Column('verified', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('verified_at', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('affected_segment_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['affected_segment_id'], ['road_segments.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_potholes_id'), 'potholes', ['id'], unique=False)
    # GIST index on potholes location (IF NOT EXISTS)
    op.execute('CREATE INDEX IF NOT EXISTS idx_potholes_loc ON potholes USING GIST (location)')
    # BTree compound index on severity + is_active
    op.create_index('idx_pothole_severity_active', 'potholes', ['severity', 'is_active'], unique=False)

    # 5. Create construction_zones table
    op.create_table(
        'construction_zones',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('location', Geometry(geometry_type='POINT', srid=4326, from_text='ST_GeomFromEWKT', name='geometry'), nullable=False),
        sa.Column('affected_segment_ids', postgresql.ARRAY(sa.Integer()), nullable=True),
        sa.Column('radius_m', sa.Float(), server_default='200.0', nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('severity', sa.String(length=50), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_construction_zones_id'), 'construction_zones', ['id'], unique=False)
    # GIST index on construction_zones location (IF NOT EXISTS)
    op.execute('CREATE INDEX IF NOT EXISTS idx_construction_loc ON construction_zones USING GIST (location)')
    # BTree compound index on is_active + end_date
    op.create_index('idx_construction_active_end', 'construction_zones', ['is_active', 'end_date'], unique=False)

    # 6. Create route_logs table
    op.create_table(
        'route_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('origin', Geometry(geometry_type='POINT', srid=4326, from_text='ST_GeomFromEWKT', name='geometry'), nullable=False),
        sa.Column('destination', Geometry(geometry_type='POINT', srid=4326, from_text='ST_GeomFromEWKT', name='geometry'), nullable=False),
        sa.Column('mode_selected', sa.String(length=50), nullable=False),
        sa.Column('route_geometry', Geometry(geometry_type='LINESTRING', srid=4326, from_text='ST_GeomFromEWKT', name='geometry'), nullable=False),
        sa.Column('distance_km', sa.Float(), nullable=False),
        sa.Column('estimated_time', sa.Float(), nullable=False),
        sa.Column('requested_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_route_logs_id'), 'route_logs', ['id'], unique=False)
    op.create_index(op.f('ix_route_logs_session_id'), 'route_logs', ['session_id'], unique=False)
    # GIST indexes on route_logs spatial columns (IF NOT EXISTS)
    op.execute('CREATE INDEX IF NOT EXISTS idx_route_logs_origin ON route_logs USING GIST (origin)')
    op.execute('CREATE INDEX IF NOT EXISTS idx_route_logs_dest ON route_logs USING GIST (destination)')
    op.execute('CREATE INDEX IF NOT EXISTS idx_route_logs_geom ON route_logs USING GIST (route_geometry)')



def downgrade() -> None:
    op.drop_index('idx_route_logs_geom', table_name='route_logs')
    op.drop_index('idx_route_logs_dest', table_name='route_logs')
    op.drop_index('idx_route_logs_origin', table_name='route_logs')
    op.drop_index(op.f('ix_route_logs_session_id'), table_name='route_logs')
    op.drop_index(op.f('ix_route_logs_id'), table_name='route_logs')
    op.drop_table('route_logs')
    
    op.drop_index('idx_construction_active_end', table_name='construction_zones')
    op.drop_index('idx_construction_loc', table_name='construction_zones')
    op.drop_index(op.f('ix_construction_zones_id'), table_name='construction_zones')
    op.drop_table('construction_zones')
    
    op.drop_index('idx_pothole_severity_active', table_name='potholes')
    op.drop_index('idx_potholes_loc', table_name='potholes')
    op.drop_index(op.f('ix_potholes_id'), table_name='potholes')
    op.drop_table('potholes')
    
    op.drop_index('idx_segment_timestamp', table_name='traffic_readings')
    op.drop_index(op.f('ix_traffic_readings_timestamp'), table_name='traffic_readings')
    op.drop_index(op.f('ix_traffic_readings_id'), table_name='traffic_readings')
    op.drop_table('traffic_readings')
    
    op.drop_index('idx_road_segments_geom', table_name='road_segments')
    op.drop_index(op.f('ix_road_segments_osm_id'), table_name='road_segments')
    op.drop_index(op.f('ix_road_segments_id'), table_name='road_segments')
    op.drop_table('road_segments')
