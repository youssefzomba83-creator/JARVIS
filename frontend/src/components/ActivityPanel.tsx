import type { ActivityItem } from '../types';

export default function ActivityPanel({ items }: { items: ActivityItem[] }) {
  return <section className="panel full-panel"><div className="panel-title"><span>ACTIVITY HISTORY</span><span className="live-dot">{items.length} EVENTS</span></div><div className="activity-table">{items.map((item) => <div key={item.id}><time>{new Date(item.created_at).toLocaleString()}</time><span className={`log-level ${item.level}`}>{item.level}</span><p>{item.message}</p></div>)}</div></section>;
}
