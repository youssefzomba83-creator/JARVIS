export interface Telemetry {
  cpu_percent: number;
  memory_percent: number;
  memory_used_gib: number;
  memory_total_gib: number;
  disk_percent: number;
  disk_free_gib: number;
  battery_percent: number | null;
  charging: boolean | null;
  cpu_temperature_c: number | null;
  uptime_seconds: number;
  network_sent_mib: number | null;
  network_received_mib: number | null;
  process_count: number;
  timestamp: number;
}

export interface JarvisConfig {
  user_name: string;
  form_of_address: string;
  language: string;
  ollama_url: string;
  model: string;
  context_length: number;
  temperature: number;
  response_length: number;
  fast_mode: boolean;
  reasoning_mode: boolean;
  wake_word: string;
  wake_word_enabled: boolean;
  voice_enabled: boolean;
  microphone_enabled: boolean;
  camera_enabled: boolean;
  hand_tracking_enabled: boolean;
  speech_speed: number;
  voice: string;
  weather_location: string;
  temperature_unit: 'celsius' | 'fahrenheit';
  transparency: number;
  animation_intensity: number;
  globe_quality: string;
  accent_color: string;
  always_on_top: boolean;
  minimize_to_tray: boolean;
  start_with_windows: boolean;
  build_mode: boolean;
  workspace: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  source?: string;
  tools?: Array<{ name: string; result: unknown }>;
}

export interface ActivityItem {
  id: number;
  level: string;
  message: string;
  created_at: string;
}

export interface WeatherData {
  location: string;
  temperature: number;
  feels_like: number;
  humidity: number;
  wind_speed: number;
  wind_unit: string;
  unit: string;
  condition: string;
  hourly: Array<{ time: string; temperature: number; condition: string }>;
  forecast: Array<{ date: string; condition: string; maximum: number; minimum: number }>;
}

export interface MemoryItem {
  id: number;
  content: string;
  category: string;
  pinned: boolean;
  created_at: string;
  updated_at: string;
}

export type AIState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'error';
