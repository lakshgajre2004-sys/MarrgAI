import React, { useState } from 'react';
import { Layers, Navigation, RefreshCw, X, Menu, Compass } from 'lucide-react';
import SearchBox from '../Map/SearchBox';
import ModeSelector from './ModeSelector';
import RouteResults from './RouteResults';
import ReportForm from './ReportForm';

export const Sidebar = ({
  origin,
  setOrigin,
  destination,
  setDestination,
  swapCoordinates,
  mode,
  setMode,
  departureTime,
  setDepartureTime,
  isRoutingLoading,
  handleRouteSearch,
  routes,
  selectedRouteId,
  setSelectedRouteId,
  onHoverRoute,
  isReportingMode,
  setIsReportingMode,
  clickedLocation,
  handleHazardSubmit,
  clearRoutes,
  clearClickedLocation
}) => {
  const [mobileExpanded, setMobileExpanded] = useState(false);

  const toggleReportingMode = () => {
    if (isReportingMode) {
      setIsReportingMode(false);
      clearClickedLocation();
    } else {
      setIsReportingMode(true);
      clearRoutes();
    }
  };

  return (
    <div
      className={`fixed md:relative bottom-0 left-0 right-0 md:bottom-auto md:left-auto md:right-auto w-full md:w-[320px] shrink-0 glass-panel z-[1000] md:z-10 flex flex-col bg-bg-1/95 border-t md:border-t-0 md:border-r border-border transition-all duration-300 ease-in-out ${
        mobileExpanded ? 'h-[85vh]' : 'h-[64px] md:h-full'
      }`}
    >
      {/* Mobile Toggle Handle */}
      <div
        className="flex md:hidden items-center justify-between px-4 h-[64px] cursor-pointer border-b border-border select-none"
        onClick={() => setMobileExpanded(!mobileExpanded)}
      >
        <div className="flex items-center gap-2">
          <Compass className="text-blue animate-spin-slow" size={20} />
          <span className="font-bold text-sm text-text-1">SmartRoute Bengaluru</span>
        </div>
        <button className="p-1 rounded bg-bg-2 border border-border text-text-2">
          {mobileExpanded ? <X size={16} /> : <Menu size={16} />}
        </button>
      </div>

      {/* Main Sidebar Contents (scrollable on mobile if expanded, always on desktop) */}
      <div className={`flex-1 flex flex-col p-5 gap-5 overflow-y-auto ${!mobileExpanded ? 'hidden md:flex' : 'flex'}`}>
        {/* Header (Desktop only) */}
        <div className="hidden md:flex items-center gap-2.5 pb-3 border-b border-border">
          <div className="bg-blue/10 text-blue p-2 rounded-lg border border-blue/20">
            <Compass size={20} className="animate-pulse" />
          </div>
          <div>
            <h1 className="text-sm font-extrabold text-text-1 leading-none">SmartRoute</h1>
            <span className="text-[9px] text-text-3 font-semibold tracking-wider uppercase mt-1 block">
              Bengaluru Optimizer
            </span>
          </div>
        </div>

        {/* Reporting Mode or Standard Routing Interface */}
        {isReportingMode ? (
          <ReportForm
            clickedLocation={clickedLocation}
            onSubmitReport={handleHazardSubmit}
            onCancel={toggleReportingMode}
            isLoading={false}
          />
        ) : (
          <>
            {/* Search boxes */}
            <div className="flex flex-col gap-3.5 relative">
              <SearchBox
                label="From"
                placeholder="Choose starting point..."
                value={origin}
                onChange={setOrigin}
                onClear={() => setOrigin(null)}
              />

              {/* Swap Button */}
              {origin && destination && (
                <button
                  type="button"
                  onClick={swapCoordinates}
                  className="absolute right-4 top-[50px] w-7 h-7 rounded-full border border-border bg-bg-2 hover:bg-bg-3 text-text-2 hover:text-text-1 transition-hover flex items-center justify-center z-10 shadow-md"
                  title="Swap locations"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="12"
                    height="12"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="m21 16-4 4-4-4" />
                    <path d="M17 20V4" />
                    <path d="m3 8 4-4 4 4" />
                    <path d="M7 4v16" />
                  </svg>
                </button>
              )}

              <SearchBox
                label="To"
                placeholder="Enter destination..."
                value={destination}
                onChange={setDestination}
                onClear={() => setDestination(null)}
              />
            </div>

            {/* Departure Time */}
            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider mb-1"
                     style={{ color: 'var(--text-3)' }}>
                Departure Time
              </label>
              <select
                value={departureTime}
                onChange={(e) => setDepartureTime(e.target.value)}
                style={{
                  background: '#1e1e1e',
                  color: '#f2f2f2',
                  border: '1px solid #444',
                  borderRadius: '8px',
                  padding: '10px 12px',
                  width: '100%',
                  fontSize: '12px',
                  fontFamily: 'inherit',
                  fontWeight: 500,
                  outline: 'none',
                  cursor: 'pointer',
                  appearance: 'none',
                  WebkitAppearance: 'none',
                  backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%239ca3af' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E")`,
                  backgroundRepeat: 'no-repeat',
                  backgroundPosition: 'right 12px center',
                  paddingRight: '36px',
                }}
              >
                <option value="now">Now</option>
                <option value="30min">In 30 minutes</option>
                <option value="1hr">In 1 hour</option>
                <option value="tomorrow9am">Tomorrow morning 9am</option>
              </select>
            </div>

            {/* ModeSelector */}
            <ModeSelector selectedMode={mode} onChange={setMode} />

            {/* Find Route Button */}
            <button
              onClick={() => {
                handleRouteSearch();
                // Minimize bottom sheet on mobile search trigger
                setMobileExpanded(false);
              }}
              disabled={!origin || !destination || isRoutingLoading}
              className="w-full h-10 bg-blue hover:bg-blue-600 disabled:bg-bg-2 disabled:text-text-3 disabled:cursor-not-allowed text-xs font-bold text-white uppercase tracking-wider rounded-lg transition-colors flex items-center justify-center gap-2 shadow-lg"
            >
              {isRoutingLoading ? (
                <>
                  <RefreshCw size={14} className="animate-spin" />
                  Finding Routes...
                </>
              ) : (
                <>
                  <Navigation size={14} className="rotate-45" />
                  Find Optimal Route
                </>
              )}
            </button>

            {/* RouteResults (if routes are found) */}
            {routes && routes.length > 0 && (
              <RouteResults
                routes={routes}
                selectedRouteId={selectedRouteId}
                onSelectRoute={setSelectedRouteId}
                onHoverRoute={onHoverRoute}
              />
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default Sidebar;
