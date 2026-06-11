import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const routeApi = {
  findRoute: async (payload) => {
    // payload: { origin: {lat, lng}, destination: {lat, lng}, mode: 'fastest'|'smoothest'|'safest', departure_time: '2024-01-15T09:00:00' }
    const response = await api.post('/route/find', payload);
    return response.data;
  },
};
