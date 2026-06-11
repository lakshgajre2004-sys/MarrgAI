import React, { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Center of Bengaluru
const BENGALURU_CENTER = [12.9716, 77.5946];

// Setup custom SVG icons to avoid Leaflet bundler asset bugs
const originIcon = L.divIcon({
  className: 'custom-origin-icon',
  html: `<div class="pulse-marker-blue"></div>`,
  iconSize: [16, 16],
  iconAnchor: [8, 8]
});

const destinationIcon = L.divIcon({
  className: 'custom-dest-icon',
  html: `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="var(--red)" width="32" height="32" style="transform: translate(-8px, -24px)">
      <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>
    </svg>
  `,
  iconSize: [16, 16],
  iconAnchor: [8, 8]
});

const reportPinIcon = L.divIcon({
  className: 'custom-report-icon',
  html: `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="var(--amber)" width="36" height="36" style="transform: translate(-10px, -28px); filter: drop-shadow(0 4px 6px rgba(0,0,0,0.4))">
      <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>
    </svg>
  `,
  iconSize: [20, 20],
  iconAnchor: [10, 10]
});

// Map events handler component to report bounds and handle clicks
const MapEventsHandler = ({
  onBoundsChange,
  onMapClick,
  isReportingMode,
  origin,
  destination,
  setOrigin,
  setDestination
}) => {
  const map = useMapEvents({
    dragend: () => {
      onBoundsChange(map);
    },
    zoomend: () => {
      onBoundsChange(map);
    },
    click: (e) => {
      if (isReportingMode) {
        onMapClick(e.latlng.lat, e.latlng.lng);
      } else {
        // Map click sets origin / destination
        if (!origin) {
          setOrigin({
            lat: e.latlng.lat,
            lng: e.latlng.lng,
            name: `Pinned (${e.latlng.lat.toFixed(5)}, ${e.latlng.lng.toFixed(5)})`
          });
        } else if (!destination) {
          setDestination({
            lat: e.latlng.lat,
            lng: e.latlng.lng,
            name: `Pinned (${e.latlng.lat.toFixed(5)}, ${e.latlng.lng.toFixed(5)})`
          });
        }
      }
    }
  });

  // Fetch initial bounds once map loads
  useEffect(() => {
    onBoundsChange(map);
  }, [map, onBoundsChange]);

  return null;
};

// Map center synchronizer when search coordinates or route changes
const MapController = ({ origin, destination, selectedRoute }) => {
  const map = useMapEvents({});

  useEffect(() => {
    if (selectedRoute && selectedRoute.geometry && selectedRoute.geometry.length > 0) {
      // Fit map to route bounds
      const bounds = L.latLngBounds(selectedRoute.geometry);
      map.fitBounds(bounds, { padding: [50, 50] });
    } else if (origin) {
      map.setView([origin.lat, origin.lng], 14);
    }
  }, [origin, selectedRoute, map]);

  return null;
};

export const MapView = ({
  origin,
  setOrigin,
  destination,
  setDestination,
  selectedRoute,
  onBoundsChange,
  isReportingMode,
  clickedLocation,
  onMapClick,
  children
}) => {
  return (
    <div className="w-full h-full relative">
      <MapContainer
        center={BENGALURU_CENTER}
        zoom={12}
        zoomControl={true}
        className="w-full h-full z-0"
      >
        {/* Dark matter tiles */}
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
        />

        {/* Handlers */}
        <MapEventsHandler
          onBoundsChange={onBoundsChange}
          onMapClick={onMapClick}
          isReportingMode={isReportingMode}
          origin={origin}
          destination={destination}
          setOrigin={setOrigin}
          setDestination={setDestination}
        />
        <MapController
          origin={origin}
          destination={destination}
          selectedRoute={selectedRoute}
        />

        {/* Origin Marker */}
        {origin && (
          <Marker position={[origin.lat, origin.lng]} icon={originIcon}>
            <Popup className="dark-popup">
              <div className="text-xs font-semibold text-white">Origin Location</div>
            </Popup>
          </Marker>
        )}

        {/* Destination Marker */}
        {destination && (
          <Marker position={[destination.lat, destination.lng]} icon={destinationIcon}>
            <Popup className="dark-popup">
              <div className="text-xs font-semibold text-white">Destination Location</div>
            </Popup>
          </Marker>
        )}

        {/* Hazard reporting click pin placement */}
        {isReportingMode && clickedLocation && (
          <Marker position={[clickedLocation.lat, clickedLocation.lng]} icon={reportPinIcon}>
            <Popup>
              <div className="text-xs font-semibold text-text-1">Report Hazard Here</div>
            </Popup>
          </Marker>
        )}

        {/* RouteLayer and HazardMarkers render as children */}
        {children}
      </MapContainer>
    </div>
  );
};

export default MapView;
