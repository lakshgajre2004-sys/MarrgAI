import React from 'react';
import RouteCard from './RouteCard';

export const RouteResults = ({ routes, selectedRouteId, onSelectRoute, onHoverRoute }) => {
  if (!routes || routes.length === 0) return null;

  return (
    <div className="w-full flex flex-col gap-3">
      <div className="flex justify-between items-center">
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-3">
          Available Routes
        </label>
        <span className="text-[10px] text-text-3 font-medium">
          Select card to focus route
        </span>
      </div>

      {/* Renders the route comparison cards side by side */}
      <div className="grid grid-cols-2 gap-2">
        {routes.map((route) => (
          <RouteCard
            key={route.route_id}
            route={route}
            isActive={route.route_id === selectedRouteId}
            onSelect={() => onSelectRoute(route.route_id)}
            onHover={onHoverRoute}
          />
        ))}
      </div>
    </div>
  );
};

export default RouteResults;
