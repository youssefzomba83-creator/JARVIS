import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, FormEvent } from 'react';
import { Activity, Bot, Camera, ChevronRight, CircuitBoard, Clock3, Code2, Maximize2, Mic, MicOff, Minus, Moon, Send, Settings2, Square, Volume2, VolumeX, X } from 'lucide-react';
import HologramEarth from './components/HologramEarth';
import AudioVisualizer from './components/AudioVisualizer';
import SystemVitals from './components/SystemVitals';
import HandTracking from './components/HandTracking';
import WeatherPanel from './components/WeatherPanel';
import SystemLog from './components/SystemLog';
import CommandCenter from './components/CommandCenter';
import SettingsPanel from './components/SettingsPanel';
import MemoryPanel from './components/MemoryPanel';
import ActivityPanel from './components/ActivityPanel';
import { api } from './services/api';
import { speakResponse } from './audio/speech';
import { useBackend } from './hooks/useBackend';
import { useJarvisStore } from './stores/useJarvisStore';
import type { ChatMessage } from './types';

interface ChatResponse {
  response: string;
  source: string;
  tools: Array<{ name: string; result: unknown }>;
}

function LocalClock() {
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  return <section className="panel clock-panel"><div className="panel-title"><span>LOCAL TIME</span><Clock3 size={14} /></div><strong className="digital-clock">{now.toLocaleTimeString()}</strong><p>{now.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</p><span className="timezone">{Intl.DateTimeFormat().resolvedOptions().timeZone}</span></section>;
}

export default function App() {
  useBackend();
  const telemetry = useJarvisStore((state) => state.telemetry);
  const config = useJarvisStore((state) => state.config);
  const activity = useJarvisStore((state) => state.activity);
  const messages = useJarvisStore((state) => state.messages);
  const aiState = useJarvisStore((state) => state.aiState);
  const connection = useJarvisStore((state) => state.connection);
  const addMessage = useJarvisStore((state) => state.addMessage);
  const setAIState = useJarvisStore((state) => state.setAIState);
  const addActivity = useJarvisStore((state) => state.addActivity);
  const mediaPlaying = useJarvisStore((state) => state.mediaPlaying);
  const toggleMedia = useJarvisStore((state) => state.toggleMedia);
  const [tab, setTab] = useState<'overview' | 'memory' | 'activity'>('overview');
  const [input, setInput] = useState('');
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);
  const [recording, setRecording] = useState(false);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const recorderStreamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const abortRef = useRef<AbortController | null>(null);

  const log = (message: string, level = 'info') => addActivity({ id: Date.now() + Math.random(), level, message, created_at: new Date().toISOString() });

  const sendMessage = async (text: string) => {
    const content = text.trim();
    if (!content || aiState === 'thinking') return;
    const userMessage: ChatMessage = { id: crypto.randomUUID(), role: 'user', content };
    addMessage(userMessage);
    setInput('');
    setAIState('thinking');
    const controller = new AbortController();
    abortRef.current = controller;
    const assistantId = crypto.randomUUID();
    let failed = false;
    try {
      const result = await api<ChatResponse>('/api/chat', { method: 'POST', body: JSON.stringify({ message: content }), signal: controller.signal });
      addMessage({ id: assistantId, role: 'assistant', content: result.response, source: result.source, tools: result.tools });
      log(result.source === 'error' ? 'AI engine returned an error' : 'Assistant response received', result.source === 'error' ? 'error' : 'info');
      if (result.source !== 'error' && config?.voice_enabled) {
        setAIState('speaking');
        await speakResponse(result.response, config.voice, (reason) => log(reason, 'warning'));
      }
    } catch (reason) {
      failed = true;
      const message = reason instanceof Error ? reason.message : 'Assistant request failed';
      addMessage({ id: assistantId, role: 'assistant', content: `I could not complete that request: ${message}`, source: 'error' });
      setAIState('error');
      log(message, 'error');
    } finally {
      abortRef.current = null;
      if (!failed) setAIState('idle');
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    sendMessage(input);
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorderStreamRef.current = stream;
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;
      recorder.ondataavailable = (event) => { if (event.data.size) chunksRef.current.push(event.data); };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        recorderStreamRef.current = null;
        setRecording(false);
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType });
        const reader = new FileReader();
        reader.onloadend = async () => {
          try {
            const data = String(reader.result).split(',')[1];
            const result = await api<{ text: string }>('/api/voice/transcribe', { method: 'POST', body: JSON.stringify({ audio: data, extension: '.webm' }) });
            if (result.text) await sendMessage(result.text);
            else log('No speech was detected', 'warning');
          } catch (reason) {
            log(reason instanceof Error ? reason.message : 'Transcription unavailable', 'error');
            setAIState('error');
          }
        };
        reader.readAsDataURL(blob);
      };
      recorder.start();
      setRecording(true);
      setAIState('listening');
      log('Microphone listening');
    } catch (reason) {
      log(reason instanceof Error ? reason.message : 'Microphone permission was not granted', 'error');
      setAIState('error');
    }
  };

  const stopRecording = () => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop();
  };

  const media = async (action: string) => {
    try {
      const result = await api<{ success: boolean; error?: string }>('/api/tools/media_control', { method: 'POST', body: JSON.stringify({ action }) });
      if (!result.success) log(result.error || 'Media command unavailable', 'warning');
      if (action === 'play_pause') toggleMedia();
    } catch (reason) {
      log(reason instanceof Error ? reason.message : 'Media command failed', 'error');
    }
  };

  return (
    <div className="app-shell" style={{ '--accent': config?.accent_color || '#00F0FF', '--transparency': `${config?.transparency || 82}%` } as CSSProperties}>
      <div className="background-grid" />
      <header className="top-bar">
        <div className="brand"><div className="brand-mark"><CircuitBoard size={22} /></div><div><strong>J.A.R.V.I.S.</strong><span>JUST A RATHER VERY INTELLIGENT SYSTEM</span></div></div>
        <nav className="main-nav">{([{ id: 'overview', label: 'OVERVIEW', icon: Bot }, { id: 'memory', label: 'MEMORY', icon: Code2 }, { id: 'activity', label: 'ACTIVITY', icon: Activity }] as const).map((item) => <button key={item.id} className={tab === item.id ? 'active' : ''} onClick={() => setTab(item.id)}><item.icon size={14} />{item.label}</button>)}</nav>
        <div className="header-actions"><span className={`connection ${connection}`}><i />{connection === 'online' ? 'AI ONLINE' : connection === 'offline' ? 'AI OFFLINE' : 'CONNECTING'}</span><button className="icon-button" title="Settings" onClick={() => setSettingsOpen(true)}><Settings2 size={17} /></button><button className="icon-button window-control" title="Minimize" onClick={() => window.jarvis?.minimize()}><Minus size={16} /></button><button className="icon-button window-control" title="Maximize" onClick={() => window.jarvis?.maximize()}><Maximize2 size={15} /></button><button className="icon-button window-control close" title="Close" onClick={() => window.jarvis?.close()}><X size={16} /></button></div>
      </header>

      <main className="dashboard-grid">
        <aside className="left-column"><SystemVitals telemetry={telemetry} /><HandTracking /></aside>
        <section className="center-column">
          {tab === 'overview' && <>
            <div className="globe-section"><HologramEarth state={aiState} /><AudioVisualizer active={recording || aiState === 'listening'} speaking={aiState === 'speaking'} /><div className="ai-state"><span className={`state-orb ${aiState}`} />{aiState.toUpperCase()}<small>{config?.model || 'qwen3.5:4b'}</small></div></div>
            <section className="panel conversation-panel"><div className="panel-title"><span>NEURAL LINK</span><span className="live-dot">LOCAL</span></div><div className="conversation-list">{messages.slice(-8).map((message) => <div key={message.id} className={`message ${message.role}`}><span>{message.role === 'user' ? 'YOU' : 'JARVIS'}</span><p>{message.content}</p>{message.source === 'error' && <small>{message.source}</small>}</div>)}</div><form className="chat-input" onSubmit={submit}><input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Ask JARVIS to build, debug, or control your system…" aria-label="Message JARVIS" /><button className="mic-button" type="button" title={recording ? 'Stop recording' : 'Push to talk'} onClick={recording ? stopRecording : startRecording}>{recording ? <MicOff size={17} /> : <Mic size={17} />}</button><button className="send-button" title="Send message"><Send size={16} /></button></form><div className="conversation-actions"><button onClick={() => abortRef.current?.abort()} disabled={!abortRef.current}><Square size={12} /> Stop generation</button><span>{aiState === 'thinking' ? 'Reasoning locally…' : 'Deterministic commands + local Ollama'}</span></div></section>
          </>}
          {tab === 'memory' && <MemoryPanel />}
          {tab === 'activity' && <ActivityPanel items={activity} />}
        </section>
        <aside className="right-column"><LocalClock /><WeatherPanel /><SystemLog items={activity} /></aside>
      </main>

      <footer className="bottom-bar"><button className="command-button" onClick={() => setCommandOpen((value) => !value)}><ChevronRight size={15} /> COMMAND CENTER</button><form className="bottom-input" onSubmit={submit}><input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Type a command or /help" /><button><Send size={14} /></button></form><div className="bottom-media"><button title="Previous track" onClick={() => media('previous')}>◀◀</button><button title="Play or pause" onClick={() => media('play_pause')}>{mediaPlaying ? 'Ⅱ' : '▶'}</button><button title="Next track" onClick={() => media('next')}>▶▶</button><button title="Volume down" onClick={() => media('volume_down')}>−</button><button title="Volume up" onClick={() => media('volume_up')}>+</button><button title="Mute" onClick={() => media('mute')}>{mediaPlaying ? <Volume2 size={15} /> : <VolumeX size={15} />}</button></div><span className="audio-status"><i /> AUDIO OUTPUT</span></footer>
      {commandOpen && <CommandCenter onCommand={sendMessage} onClose={() => setCommandOpen(false)} />}
      {settingsOpen && <SettingsPanel onClose={() => setSettingsOpen(false)} />}
      <div className="startup-scan" />
    </div>
  );
}
