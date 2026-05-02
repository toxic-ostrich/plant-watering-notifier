const BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (res.status === 204) return null;
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

export const api = {
  // Zones
  getZones: () => request('/zones'),
  createZone: (data) => request('/zones', { method: 'POST', body: JSON.stringify(data) }),
  updateZone: (id, data) => request(`/zones/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteZone: (id) => request(`/zones/${id}`, { method: 'DELETE' }),

  // Plants
  getPlants: () => request('/plants'),
  createPlant: (data) => request('/plants', { method: 'POST', body: JSON.stringify(data) }),
  updatePlant: (id, data) => request(`/plants/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deletePlant: (id) => request(`/plants/${id}`, { method: 'DELETE' }),
  searchSpecies: (q) => request(`/plants/search-species?q=${encodeURIComponent(q)}`),
  getPlantCare: (id) => request(`/plants/${id}/care`),
  setManualCare: (id, data) => request(`/plants/${id}/care/manual`, { method: 'POST', body: JSON.stringify(data) }),
  waterPlant: (id) => request(`/plants/${id}/water`, { method: 'POST' }),

  // Watering
  confirmAll: () => request('/watering/confirm-all', { method: 'POST' }),
  skipToday: () => request('/watering/skip', { method: 'POST' }),
  getWateringLog: (days = 7) => request(`/watering/log?days=${days}`),

  // Weather
  getCurrentWeather: () => request('/weather/current'),
  getWeatherHistory: (hours = 48) => request(`/weather/history?hours=${hours}`),

  // Settings
  getSettings: () => request('/settings'),
  updateSetting: (key, value) => request('/settings', { method: 'PUT', body: JSON.stringify({ key, value }) }),
};
