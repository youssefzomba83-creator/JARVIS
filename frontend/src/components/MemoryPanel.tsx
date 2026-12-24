import { useEffect, useState } from 'react';
import { Pin, Plus, Search, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import type { MemoryItem } from '../types';

export default function MemoryPanel() {
  const [items, setItems] = useState<MemoryItem[]>([]);
  const [query, setQuery] = useState('');
  const [content, setContent] = useState('');
  const [error, setError] = useState('');
  const load = async () => setItems(await api<MemoryItem[]>(`/api/memory?query=${encodeURIComponent(query)}`));
  useEffect(() => { load().catch((reason) => setError(reason.message)); }, [query]);
  const add = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!content.trim()) return;
    await api('/api/memory', { method: 'POST', body: JSON.stringify({ content, category: 'personal' }) });
    setContent('');
    await load();
  };
  return (
    <section className="panel full-panel">
      <div className="panel-title"><span>PERSONAL MEMORY</span><span className="live-dot">SQLITE</span></div>
      <form className="memory-add" onSubmit={add}><input value={content} onChange={(event) => setContent(event.target.value)} placeholder="Remember a fact, preference, or project…" /><button><Plus size={15} /> Save</button></form>
      <label className="search-field"><Search size={14} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search memories" /></label>
      <div className="memory-list">{items.map((item) => <article key={item.id}><div><span className="tag">{item.category}</span>{item.pinned && <Pin size={13} />}</div><p>{item.content}</p><button className="icon-button" title="Delete memory" onClick={async () => { await api(`/api/memory/${item.id}`, { method: 'DELETE' }); load(); }}><Trash2 size={14} /></button></article>)}</div>
      {error && <p className="error-text">{error}</p>}
    </section>
  );
}
