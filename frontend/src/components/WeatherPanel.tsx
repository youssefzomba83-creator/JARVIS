import { useState } from 'react';
import { CloudSun, MapPin, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { useJarvisStore } from '../stores/useJarvisStore';
import type { JarvisConfig, WeatherData } from '../types';

export default function WeatherPanel() {
  const weather = useJarvisStore((state) => state.weather);
  const setWeather = useJarvisStore((state) => state.setWeather);
  const config = useJarvisStore((state) => state.config);
  const [location, setLocation] = useState(config?.weather_location || 'London');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const load = async (place = location, unit = config?.temperature_unit || 'celsius') => {
    setLoading(true);
    setError('');
    try {
      const data = await api<WeatherData>(`/api/weather?location=${encodeURIComponent(place)}&unit=${unit}`);
      setWeather(data);
      setLocation(place);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Weather unavailable');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="panel weather-panel">
      <div className="panel-title"><span>WEATHER</span><button className="icon-button" title="Refresh weather" onClick={() => load()} disabled={loading}><RefreshCw size={13} className={loading ? 'spin' : ''} /></button></div>
      <form className="location-form" onSubmit={(event) => { event.preventDefault(); load(); }}>
        <MapPin size={13} /><input value={location} onChange={(event) => setLocation(event.target.value)} aria-label="Weather location" /><button type="submit">GO</button>
      </form>
      {weather ? <>
        <div className="weather-current"><CloudSun size={32} /><div><strong>{weather.temperature}°{weather.unit === 'celsius' ? 'C' : 'F'}</strong><span>{weather.condition}</span></div></div>
        <div className="weather-meta"><span>Feels {weather.feels_like}°</span><span>Humidity {weather.humidity}%</span><span>Wind {weather.wind_speed} {weather.wind_unit}</span></div>
        <p className="weather-location">{weather.location}</p>
        <div className="forecast-strip">{weather.forecast.slice(0, 5).map((day) => <div key={day.date}><span>{new Date(`${day.date}T12:00:00`).toLocaleDateString(undefined, { weekday: 'short' })}</span><strong>{day.maximum}°</strong><small>{day.minimum}°</small></div>)}</div>
      </> : <div className="empty-state"><CloudSun size={28} /><p>Enter a location to retrieve live weather.</p></div>}
      {error && <p className="error-text">{error}</p>}
      <button className="text-button unit-toggle" onClick={async () => { const unit = config?.temperature_unit === 'fahrenheit' ? 'celsius' : 'fahrenheit'; if (config) { const saved = await api<JarvisConfig>('/api/config', { method: 'PATCH', body: JSON.stringify({ values: { temperature_unit: unit } }) }); useJarvisStore.getState().setConfig(saved); } await load(location, unit); }}>Unit: {config?.temperature_unit === 'fahrenheit' ? 'Fahrenheit' : 'Celsius'}</button>
    </section>
  );
}
