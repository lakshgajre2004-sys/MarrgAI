import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const hazardApi = {
  getActiveHazards: async (bounds = '') => {
    // bounds format: 'lat1,lng1,lat2,lng2'
    const response = await api.get('/hazards/active', {
      params: { bounds },
    });
    return response.data;
  },
  
  reportPothole: async (payload) => {
    // payload: { lat, lng, severity, description, photo_url, reported_by }
    const response = await api.post('/hazards/report', payload);
    return response.data;
  },
  
  createConstruction: async (payload) => {
    // payload: { name, lat, lng, radius_m, start_date, end_date, severity, description }
    const response = await api.post('/hazards/construction', payload);
    return response.data;
  },
  
  verifyPothole: async (id) => {
    const response = await api.put(`/hazards/potholes/${id}/verify`);
    return response.data;
  },
};
