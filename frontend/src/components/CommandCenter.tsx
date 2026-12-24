import { useState } from 'react';
import { ChevronUp, Play, Pause, SkipBack, SkipForward, Volume2, VolumeX, X } from 'lucide-react';
import { api } from '../services/api';
import { useJarvisStore } from '../stores/useJarvisStore';

export default function CommandCenter({ onCommand, onClose }: { onCommand: (command: string) => void; onClose: () => void }) {
  const [open, setOpen] = useState(true);
  const mediaPlaying = useJarvisStore((state) => state.mediaPlaying);
  const toggleMedia = useJarvisStore((state) => state.toggleMedia);
  const media = async (action: string) => {
    const result = await api<{ success: boolean; error?: string }>(`/api/tools/media_control`, { method: 'POST', body: JSON.stringify({ action }) });
    if (action === 'play_pause' || action === 'play' || action === 'pause') toggleMedia();
    if (!result.success) useJarvisStore.getState().addActivity({ id: Date.now(), level: 'error', message: result.error || 'Media command failed', created_at: new Date().toISOString() });
  };
  if (!open) return <button className="command-launcher" onClick={() => setOpen(true)}><ChevronUp size={16} /> COMMAND CENTER</button>;
  return (
    <div className="command-center">
      <div className="command-header"><span>COMMAND CENTER</span><button className="icon-button" onClick={() => { setOpen(false); onClose(); }}><X size={14} /></button></div>
      <div className="command-grid">
        <button onClick={() => onCommand('open Visual Studio Code')}>VS CODE</button>
        <button onClick={() => onCommand('open terminal')}>TERMINAL</button>
        <button onClick={() => onCommand('/weather')}>WEATHER</button>
        <button onClick={() => onCommand('/vitals')}>VITALS</button>
        <button onClick={() => onCommand('/memory')}>MEMORY</button>
        <button onClick={() => onCommand('/help')}>HELP</button>
      </div>
      <div className="media-controls">
        <button title="Previous track" onClick={() => media('previous')}><SkipBack size={15} /></button>
        <button title="Play or pause" onClick={() => media('play_pause')}>{mediaPlaying ? <Pause size={15} /> : <Play size={15} />}</button>
        <button title="Next track" onClick={() => media('next')}><SkipForward size={15} /></button>
        <button title="Volume down" onClick={() => media('volume_down')}><Volume2 size={15} /></button>
        <button title="Mute" onClick={() => media('mute')}><VolumeX size={15} /></button>
      </div>
    </div>
  );
}
