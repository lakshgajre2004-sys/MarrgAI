import React, { useState, useEffect } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AlertTriangle, ShieldAlert, Compass } from 'lucide-react';

// Hooks
import { useRoute } from './hooks/useRoute';
import { useHazards } from './hooks/useHazards';
import { useMapBounds } from './hooks/useMapBounds';

// Components
import MapView from './components/Map/MapView';
import RouteLayer from './components/Map/RouteLayer';
import HazardMarkers from './components/Map/HazardMarkers';
import Sidebar from './components/Sidebar/Sidebar';
import StatsPanel from './components/Dashboard/StatsPanel';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function MainApp() {
  const {
    routes,
    selectedRoute,
    selectedRouteId,
    setSelectedRouteId,
    origin,
    setOrigin,
    destination,
    setDestination,
    mode,
    setMode,
    departureTime,
    setDepartureTime,
    findRoute,
    isLoading: isRoutingLoading,
    swapCoordinates,
    clearRoutes
  } = useRoute();

  const { boundsStr, updateBounds } = useMapBounds();
  const { potholes, constructionZones, reportPothole, createConstruction, verifyPothole } = useHazards(boundsStr);

  const [isReportingMode, setIsReportingMode] = useState(false);
  const [clickedLocation, setClickedLocation] = useState(null); // { lat, lng }
  const [hoveredRouteId, setHoveredRouteId] = useState(null);

  const resolveDepartureTime = (key) => {
    const now = new Date();
    switch (key) {
      case '30min': {
        const d = new Date(now); d.setMinutes(d.getMinutes() + 30); return d.toISOString();
      }
      case '1hr': {
        const d = new Date(now); d.setHours(d.getHours() + 1); return d.toISOString();
      }
      case 'tomorrow9am': {
        const d = new Date(now); d.setDate(d.getDate() + 1); d.setHours(9, 0, 0, 0); return d.toISOString();
      }
      case 'now':
      default:
        return now.toISOString();
    }
  };

  const handleRouteSearch = () => {
    if (!origin || !destination) return;
    findRoute({
      origin: { lat: origin.lat, lng: origin.lng },
      destination: { lat: destination.lat, lng: destination.lng },
      mode,
      departure_time: resolveDepartureTime(departureTime)
    });
  };

  useEffect(() => {
    if (origin && destination) {
      handleRouteSearch();
    }
  }, [origin, destination, mode, departureTime]);

  const handleHazardSubmit = (hazardData) => {
    if (hazardData.type === 'pothole') {
      reportPothole({
        lat: hazardData.lat,
        lng: hazardData.lng,
        severity: hazardData.severity,
        description: hazardData.description,
        photo_url: hazardData.photo_url || '',
        reported_by: hazardData.reported_by || 'Citizen'
      }, {
        onSuccess: () => {
          setIsReportingMode(false);
          setClickedLocation(null);
        }
      });
    } else {
      createConstruction({
        name: hazardData.name,
        lat: hazardData.lat,
        lng: hazardData.lng,
        radius_m: hazardData.radius_m,
        start_date: hazardData.start_date,
        end_date: hazardData.end_date,
        severity: hazardData.severity,
        description: hazardData.description
      }, {
        onSuccess: () => {
          setIsReportingMode(false);
          setClickedLocation(null);
        }
      });
    }
  };

  return (
    <div className="w-screen h-screen flex flex-col md:flex-row relative overflow-hidden bg-bg-0 text-text-1">
      {/* 1. LEFT SIDEBAR (Standard & Reporting Mode wrapper) */}
      <Sidebar
        origin={origin}
        setOrigin={setOrigin}
        destination={destination}
        setDestination={setDestination}
        swapCoordinates={swapCoordinates}
        mode={mode}
        setMode={setMode}
        departureTime={departureTime}
        setDepartureTime={setDepartureTime}
        isRoutingLoading={isRoutingLoading}
        handleRouteSearch={handleRouteSearch}
        routes={routes}
        selectedRouteId={selectedRouteId}
        setSelectedRouteId={setSelectedRouteId}
        onHoverRoute={setHoveredRouteId}
        isReportingMode={isReportingMode}
        setIsReportingMode={setIsReportingMode}
        clickedLocation={clickedLocation}
        handleHazardSubmit={handleHazardSubmit}
        clearRoutes={clearRoutes}
        clearClickedLocation={() => setClickedLocation(null)}
      />

      {/* 2. FULL SCREEN MAP BACKDROP */}
      <div className="flex-1 h-full relative">
        <MapView
          origin={origin}
          setOrigin={setOrigin}
          destination={destination}
          setDestination={setDestination}
          selectedRoute={selectedRoute}
          onBoundsChange={updateBounds}
          isReportingMode={isReportingMode}
          clickedLocation={clickedLocation}
          onMapClick={(lat, lng) => setClickedLocation({ lat, lng })}
        >
          {/* Route Layers */}
          <RouteLayer
            routes={routes}
            selectedRouteId={selectedRouteId}
            onSelectRoute={setSelectedRouteId}
            hoveredRouteId={hoveredRouteId}
          />
          
          {/* Active Hazards Cluster Markers */}
          <HazardMarkers
            potholes={potholes}
            constructionZones={constructionZones}
            onVerifyPothole={verifyPothole}
          />
        </MapView>

        {/* 3. RIGHT OVERLAY: COLLAPSIBLE STATS MINI DASHBOARD */}
        <StatsPanel
          activePotholesCount={potholes.length}
          activeConstructionCount={constructionZones.length}
        />

        {/* 4. FLOATING ACTION BUTTON FOR HAZARDS */}
        <button
          onClick={() => {
            if (isReportingMode) {
              setIsReportingMode(false);
              setClickedLocation(null);
            } else {
              setIsReportingMode(true);
              clearRoutes();
            }
          }}
          className={`absolute bottom-4 left-4 md:left-[340px] z-[1000] py-3 px-5 rounded-full font-bold text-xs uppercase tracking-wider transition-all duration-200 flex items-center gap-2 shadow-2xl border ${
            isReportingMode
              ? 'bg-red border-red-500/20 text-text-1 hover:bg-red/90'
              : 'bg-bg-1 border-border text-amber hover:bg-bg-2 hover:border-amber/50'
          }`}
        >
          {isReportingMode ? (
            <>
              <ShieldAlert size={14} className="animate-pulse" />
              <span>Cancel Report</span>
            </>
          ) : (
            <>
              <AlertTriangle size={14} />
              <span>Report Road Hazard</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <MainApp />
    </QueryClientProvider>
  );
}
