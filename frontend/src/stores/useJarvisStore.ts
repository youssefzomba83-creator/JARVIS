import { create } from 'zustand';
import type { AIState, ActivityItem, JarvisConfig, ChatMessage, Telemetry, WeatherData } from '../types';

interface JarvisState {
  telemetry: Telemetry | null;
  config: JarvisConfig | null;
  weather: WeatherData | null;
  activity: ActivityItem[];
  messages: ChatMessage[];
  aiState: AIState;
  connection: 'connecting' | 'online' | 'offline';
  globeRotation: number;
  globeZoom: number;
  mediaPlaying: boolean;
  setTelemetry: (telemetry: Telemetry) => void;
  setConfig: (config: JarvisConfig) => void;
  setWeather: (weather: WeatherData) => void;
  setActivity: (activity: ActivityItem[]) => void;
  addActivity: (activity: ActivityItem) => void;
  addMessage: (message: ChatMessage) => void;
  updateMessage: (id: string, content: string) => void;
  setAIState: (state: AIState) => void;
  setConnection: (connection: 'connecting' | 'online' | 'offline') => void;
  rotateGlobe: (delta: number) => void;
  zoomGlobe: (delta: number) => void;
  resetGlobe: () => void;
  toggleMedia: () => void;
}

export const useJarvisStore = create<JarvisState>((set) => ({
  telemetry: null,
  config: null,
  weather: null,
  activity: [],
  messages: [{ id: 'welcome', role: 'assistant', content: 'Always, Sir. How may I assist you?', source: 'system' }],
  aiState: 'idle',
  connection: 'connecting',
  globeRotation: 0,
  globeZoom: 1,
  mediaPlaying: false,
  setTelemetry: (telemetry) => set({ telemetry }),
  setConfig: (config) => set({ config }),
  setWeather: (weather) => set({ weather }),
  setActivity: (activity) => set({ activity }),
  addActivity: (activity) => set((state) => ({ activity: [activity, ...state.activity].slice(0, 100) })),
  addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
  updateMessage: (id, content) => set((state) => ({ messages: state.messages.map((message) => message.id === id ? { ...message, content } : message) })),
  setAIState: (aiState) => set({ aiState }),
  setConnection: (connection) => set({ connection }),
  rotateGlobe: (delta) => set((state) => ({ globeRotation: state.globeRotation + delta })),
  zoomGlobe: (delta) => set((state) => ({ globeZoom: Math.min(2.5, Math.max(0.55, state.globeZoom + delta)) })),
  resetGlobe: () => set({ globeRotation: 0, globeZoom: 1 }),
  toggleMedia: () => set((state) => ({ mediaPlaying: !state.mediaPlaying })),
}));
