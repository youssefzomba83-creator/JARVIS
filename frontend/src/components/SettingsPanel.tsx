import { useEffect, useState } from 'react';
import { Activity, Save, ShieldCheck, X } from 'lucide-react';
import { api } from '../services/api';
import { useJarvisStore } from '../stores/useJarvisStore';
import type { JarvisConfig } from '../types';

interface DiagnosticCheck { name: string; passed: boolean; detail: string }

export default function SettingsPanel({ onClose }: { onClose: () => void }) {
  const config = useJarvisStore((state) => state.config);
  const setConfig = useJarvisStore((state) => state.setConfig);
  const [draft, setDraft] = useState<JarvisConfig | null>(config);
  const [message, setMessage] = useState('');
  const [checks, setChecks] = useState<DiagnosticCheck[]>([]);
  useEffect(() => setDraft(config), [config]);
  if (!draft) return null;
  const update = <K extends keyof JarvisConfig>(key: K, value: JarvisConfig[K]) => setDraft((current) => current ? { ...current, [key]: value } : current);
  const save = async () => {
    const saved = await api<JarvisConfig>('/api/config', { method: 'PATCH', body: JSON.stringify({ values: draft }) });
    setConfig(saved);
    setMessage('Settings saved and persisted.');
    window.jarvis?.setAlwaysOnTop(saved.always_on_top);
  };
  const diagnostics = async () => {
    const result = await api<{ checks: DiagnosticCheck[] }>('/api/diagnostics');
    setChecks(result.checks);
  };
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Settings center">
      <div className="settings-modal panel">
        <div className="panel-title"><span>SETTINGS CENTER</span><button className="icon-button" onClick={onClose}><X size={16} /></button></div>
        <div className="settings-scroll">
          <section><h3>GENERAL</h3><label>Form of address<input value={draft.form_of_address} onChange={(event) => update('form_of_address', event.target.value)} /></label><label>Weather location<input value={draft.weather_location} onChange={(event) => update('weather_location', event.target.value)} /></label><label className="check-label"><input type="checkbox" checked={draft.always_on_top} onChange={(event) => update('always_on_top', event.target.checked)} /> Always on top</label><label className="check-label"><input type="checkbox" checked={draft.voice_enabled} onChange={(event) => update('voice_enabled', event.target.checked)} /> Voice responses</label></section>
          <section><h3>LOCAL AI ENGINE</h3><label>Ollama connection<input value={draft.ollama_url} onChange={(event) => update('ollama_url', event.target.value)} /></label><label>Model<input value={draft.model} onChange={(event) => update('model', event.target.value)} /></label><label>Context length<input type="number" value={draft.context_length} onChange={(event) => update('context_length', Number(event.target.value))} /></label><label className="check-label"><input type="checkbox" checked={draft.fast_mode} onChange={(event) => update('fast_mode', event.target.checked)} /> Fast response mode</label></section>
          <section><h3>PRIVACY & CODING</h3><label>Coding workspace<input value={draft.workspace} onChange={(event) => update('workspace', event.target.value)} placeholder="Absolute folder path selected by you" /></label><label className="check-label build-mode"><input type="checkbox" checked={draft.build_mode} onChange={(event) => update('build_mode', event.target.checked)} /><ShieldCheck size={15} /> Enable build mode (file writes and allowlisted test commands)</label><p className="panel-hint">Build mode is required before the AI can modify workspace files. Sensitive files, path escapes, shell operators, and non-allowlisted commands are blocked.</p></section>
          <section><h3>APPEARANCE</h3><label>Transparency <input type="range" min="40" max="100" value={draft.transparency} onChange={(event) => update('transparency', Number(event.target.value))} /></label><label>Animation intensity <input type="range" min="0" max="100" value={draft.animation_intensity} onChange={(event) => update('animation_intensity', Number(event.target.value))} /></label><label>Globe quality<select value={draft.globe_quality} onChange={(event) => update('globe_quality', event.target.value)}><option value="high">High</option><option value="balanced">Balanced</option><option value="performance">Performance</option></select></label></section>
          <section><h3>DIAGNOSTICS</h3><button className="secondary-button" onClick={diagnostics}><Activity size={14} /> Run diagnostics</button>{checks.length > 0 && <div className="diagnostic-list">{checks.map((check) => <div key={check.name} className={check.passed ? 'pass' : 'fail'}><strong>{check.passed ? 'PASS' : 'CHECK'}</strong><span>{check.name}</span><small>{check.detail}</small></div>)}</div>}</section>
        </div>
        <div className="settings-actions">{message && <span className="success-text">{message}</span>}<button className="secondary-button" onClick={onClose}>Cancel</button><button className="primary-button" onClick={save}><Save size={14} /> Save settings</button></div>
      </div>
    </div>
  );
}
