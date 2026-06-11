import React, { useEffect, useState } from 'react';
import { Polyline } from 'react-leaflet';

export const RouteLayer = ({ routes, selectedRouteId, onSelectRoute, hoveredRouteId }) => {
  const [visibleSegmentCount, setVisibleSegmentCount] = useState(0);

  useEffect(() => {
    setVisibleSegmentCount(0);
    if (!routes || routes.length === 0) return;

    const activeRoute = routes.find((r) => r.route_id === selectedRouteId);
    if (!activeRoute || !activeRoute.segment_colors) return;

    const totalSegments = activeRoute.segment_colors.length;
    let current = 0;
    
    // Draw segments progressively
    const interval = setInterval(() => {
      current += 1;
      if (current >= totalSegments) {
        setVisibleSegmentCount(totalSegments);
        clearInterval(interval);
      } else {
        setVisibleSegmentCount(current);
      }
    }, 35); // 35ms per segment for a quick, smooth drawing effect

    return () => clearInterval(interval);
  }, [routes, selectedRouteId]);

  if (!routes || routes.length === 0) return null;

  return (
    <>
      {routes.map((route) => {
        const isSelected = route.route_id === selectedRouteId;
        const isHovered = route.route_id === hoveredRouteId;
        
        // Alternate route (not selected) draws as a thin gray dashed line
        if (!isSelected) {
          return (
            <Polyline
              key={route.route_id}
              positions={route.geometry}
              pathOptions={{
                color: '#6b7280', // muted gray
                weight: isHovered ? 8 : 4,
                opacity: 0.6,
                dashArray: '8 8',
                lineJoin: 'round',
              }}
              eventHandlers={{
                click: () => onSelectRoute(route.route_id),
              }}
            />
          );
        }

        // Selected active route draws segment-by-segment with colors
        const geom = route.geometry;
        const colors = route.segment_colors || [];
        const pointsPerColor = Math.max(1, Math.floor(geom.length / colors.length));

        // Background highlight path
        const defaultColor = route.mode === 'fastest' ? 'var(--blue)' : (route.mode === 'smoothest' ? 'var(--green)' : 'var(--purple)');

        return (
          <React.Fragment key={route.route_id}>
            {/* Outline highlight shadow */}
            <Polyline
              positions={geom}
              pathOptions={{
                color: defaultColor,
                weight: isHovered ? 12 : 8,
                opacity: 0.15,
                lineJoin: 'round',
              }}
            />

            {/* Segment polylines */}
            {colors.slice(0, visibleSegmentCount).map((color, idx) => {
              const start = idx * pointsPerColor;
              const end = idx === colors.length - 1 ? geom.length : (idx + 1) * pointsPerColor + 1;
              const slice = geom.slice(start, end);

              if (slice.length < 2) return null;

              // Segment styling
              let hexColor = 'var(--blue)';
              let dashArray = null;
              let className = '';

              if (color === 'red') {
                hexColor = 'var(--red)';
              } else if (color === 'yellow') {
                hexColor = 'var(--amber)';
              } else if (color === 'green') {
                hexColor = 'var(--green)';
              } else if (color === 'orange') {
                hexColor = 'var(--orange)';
                dashArray = '8 4';
                className = 'route-dashed';
              } else if (color === 'brown') {
                hexColor = '#a16207'; // Pothole segment
                dashArray = '3 3';
                className = 'route-dotted';
              }

              return (
                <Polyline
                  key={`${route.route_id}-seg-${idx}`}
                  positions={slice}
                  pathOptions={{
                    color: hexColor,
                    weight: isHovered ? 8 : 5,
                    opacity: 0.95,
                    dashArray: dashArray,
                    lineJoin: 'round',
                    className: className,
                  }}
                  eventHandlers={{
                    click: () => onSelectRoute(route.route_id),
                  }}
                />
              );
            })}
          </React.Fragment>
        );
      })}
    </>
  );
};

export default RouteLayer;
