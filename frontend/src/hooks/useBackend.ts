import { useEffect } from 'react';
import { api } from '../services/api';
import { useJarvisStore } from '../stores/useJarvisStore';
import type { ActivityItem, JarvisConfig, Telemetry, WeatherData } from '../types';

interface Status {
  config: JarvisConfig;
  telemetry: Telemetry;
  activity?: ActivityItem[];
}

export function useBackend() {
  const setTelemetry = useJarvisStore((state) => state.setTelemetry);
  const setConfig = useJarvisStore((state) => state.setConfig);
  const setWeather = useJarvisStore((state) => state.setWeather);
  const setActivity = useJarvisStore((state) => state.setActivity);
  const setConnection = useJarvisStore((state) => state.setConnection);

  useEffect(() => {
    let disposed = false;
    const load = async () => {
      try {
        const status = await api<Status>('/api/status');
        if (disposed) return;
        setConfig(status.config);
        setTelemetry(status.telemetry);
        setConnection('online');
        const [activity, weather] = await Promise.all([
          api<ActivityItem[]>('/api/activity').catch(() => []),
          api<WeatherData>(`/api/weather?location=${encodeURIComponent(status.config.weather_location)}&unit=${status.config.temperature_unit}`).catch(() => null),
        ]);
        if (!disposed) {
          setActivity(activity);
          if (weather) setWeather(weather);
        }
      } catch {
        if (!disposed) setConnection('offline');
      }
    };
    load();
    const telemetryTimer = window.setInterval(async () => {
      try {
        setTelemetry(await api<Telemetry>('/api/telemetry'));
        setConnection('online');
      } catch {
        setConnection('offline');
      }
    }, 1000);
    return () => {
      disposed = true;
      window.clearInterval(telemetryTimer);
    };
  }, [setActivity, setConfig, setConnection, setTelemetry, setWeather]);
}
