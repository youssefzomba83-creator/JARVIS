import type { ReactNode } from 'react';
import { Cpu, HardDrive, MemoryStick, BatteryCharging } from 'lucide-react';
import type { Telemetry } from '../types';

function Segments({ value, label, icon }: { value: number | null; label: string; icon: ReactNode }) {
  const safeValue = value ?? 0;
  return (
    <div className="vital">
      <div className="vital-heading">{icon}<span>{label}</span><strong>{value === null ? 'N/A' : `${value}%`}</strong></div>
      <div className="segments" aria-label={`${label}: ${value ?? 'unavailable'}`}>
        {Array.from({ length: 20 }, (_, index) => <i key={index} className={index < Math.round(safeValue / 5) ? 'filled' : ''} />)}
      </div>
    </div>
  );
}

export default function SystemVitals({ telemetry }: { telemetry: Telemetry | null }) {
  return (
    <section className="panel vitals-panel">
      <div className="panel-title"><span>SYSTEM VITALS</span><span className="live-dot">LIVE</span></div>
      <Segments value={telemetry?.cpu_percent ?? null} label="CPU LOAD" icon={<Cpu size={14} />} />
      <Segments value={telemetry?.memory_percent ?? null} label="MEMORY" icon={<MemoryStick size={14} />} />
      <Segments value={telemetry?.disk_percent ?? null} label="STORAGE" icon={<HardDrive size={14} />} />
      <div className="vital battery-vital">
        <BatteryCharging size={15} />
        <span>Battery</span>
        <strong>{telemetry?.battery_percent == null ? 'Desktop / N/A' : `${telemetry.battery_percent}%${telemetry.charging ? ' · charging' : ''}`}</strong>
      </div>
      <div className="vital-meta"><span>RAM {telemetry ? `${telemetry.memory_used_gib}/${telemetry.memory_total_gib} GiB` : '—'}</span><span>PROC {telemetry?.process_count ?? '—'}</span></div>
    </section>
  );
}
