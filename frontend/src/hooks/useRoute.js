import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { routeApi } from '../api/routeApi';

export const useRoute = () => {
  const [routes, setRoutes] = useState([]);
  const [selectedRouteId, setSelectedRouteId] = useState(null);
  const [origin, setOrigin] = useState({ lat: 12.9170, lng: 77.6229, name: 'Silk Board, Bengaluru' });
  const [destination, setDestination] = useState({ lat: 12.9716, lng: 77.5946, name: 'Indiranagar, Bengaluru' });
  const [mode, setMode] = useState('fastest');
  const [departureTime, setDepartureTime] = useState('now');

  const findRouteMutation = useMutation({
    mutationFn: routeApi.findRoute,
    onSuccess: (data) => {
      if (data && data.routes && data.routes.length > 0) {
        setRoutes(data.routes);
        setSelectedRouteId(data.routes[0].route_id);
      } else {
        setRoutes([]);
        setSelectedRouteId(null);
      }
    },
    onError: (error) => {
      console.error('Error finding route:', error);
      setRoutes([]);
      setSelectedRouteId(null);
    }
  });

  const selectedRoute = routes.find(r => r.route_id === selectedRouteId) || null;

  const swapCoordinates = () => {
    const temp = origin;
    setOrigin(destination);
    setDestination(temp);
  };

  const clearRoutes = () => {
    setRoutes([]);
    setSelectedRouteId(null);
  };

  return {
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
    findRoute: findRouteMutation.mutate,
    isLoading: findRouteMutation.isPending,
    isError: findRouteMutation.isError,
    error: findRouteMutation.error,
    swapCoordinates,
    clearRoutes
  };
};
