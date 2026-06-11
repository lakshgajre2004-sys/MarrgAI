import { useState, useEffect, useCallback } from 'react';

export const useMapBounds = () => {
  const [boundsStr, setBoundsStr] = useState('');
  const [tempBounds, setTempBounds] = useState('');

  // Debounce the temporary bounds string to limit API requests
  useEffect(() => {
    if (!tempBounds) return;
    const handler = setTimeout(() => {
      setBoundsStr(tempBounds);
    }, 500);

    return () => clearTimeout(handler);
  }, [tempBounds]);

  const updateBounds = useCallback((map) => {
    if (!map) return;
    try {
      const bounds = map.getBounds();
      const sw = bounds.getSouthWest();
      const ne = bounds.getNorthEast();
      const formatted = `${sw.lat.toFixed(6)},${sw.lng.toFixed(6)},${ne.lat.toFixed(6)},${ne.lng.toFixed(6)}`;
      setTempBounds(formatted);
    } catch (e) {
      console.error('[useMapBounds] Error getting bounds:', e);
    }
  }, []);

  return {
    boundsStr,
    updateBounds,
  };
};

export default useMapBounds;
