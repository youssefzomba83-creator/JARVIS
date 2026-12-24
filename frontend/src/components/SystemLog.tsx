import type { ActivityItem } from '../types';

export default function SystemLog({ items }: { items: ActivityItem[] }) {
  return (
    <section className="panel log-panel">
      <div className="panel-title"><span>SYSTEM LOG</span><span className="live-dot">STREAM</span></div>
      <div className="log-list">
        {items.length === 0 && <p className="muted">Waiting for system events…</p>}
        {items.slice(0, 12).map((item) => (
          <div className="log-entry" key={item.id}>
            <time>{new Date(item.created_at).toLocaleTimeString()}</time>
            <span className={`log-level ${item.level}`}>{item.level.toUpperCase()}</span>
            <p>{item.message}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
