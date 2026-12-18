import { useState, useEffect, useCallback } from 'react';
import { api } from '../api/client';
import { Users, Search, ChevronRight, RefreshCw, Plus, Minus } from 'lucide-react';

function formatTs(ts: number) {
  return new Date(ts * 1000).toLocaleDateString('en-IN');
}

export default function AdminUsers() {
  const [users, setUsers] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<any | null>(null);
  const [detail, setDetail] = useState<any | null>(null);
  const [adjustAmount, setAdjustAmount] = useState(0);
  const [adjustReason, setAdjustReason] = useState('');
  const [adjustLoading, setAdjustLoading] = useState(false);
  const [note, setNote] = useState('');
  const [noteLoading, setNoteLoading] = useState(false);

  const PAGE_SIZE = 30;

  const load = useCallback(async (p = 1) => {
    setLoading(true);
    try {
      const res = await api.v1.admin.users.list({ page: p, page_size: PAGE_SIZE, search: search || undefined });
      setUsers(res.users);
      setTotal(res.total);
      setPage(p);
    } catch { /* ignore */ } finally { setLoading(false); }
  }, [search]);

  useEffect(() => { load(1); }, [load]);

  const openDetail = async (u: any) => {
    setSelected(u);
    try {
      const d = await api.v1.admin.users.get(u.id);
      setDetail(d);
    } catch { setDetail(null); }
  };

  const handleAdjust = async () => {
    if (!selected || !adjustReason.trim()) return;
    setAdjustLoading(true);
    try {
      const res = await api.v1.admin.users.adjustCredits(selected.id, adjustAmount, adjustReason);
      setDetail((prev: any) => prev ? { ...prev, wallet_balance: res.new_balance } : prev);
      setSelected((prev: any) => prev ? { ...prev, wallet_balance: res.new_balance } : prev);
      setAdjustAmount(0); setAdjustReason('');
    } catch (e: any) { alert(e.message); } finally { setAdjustLoading(false); }
  };

  const handleAddNote = async () => {
    if (!selected || !note.trim()) return;
    setNoteLoading(true);
    try {
      await api.v1.admin.users.addNote(selected.id, note);
      setNote('');
      const d = await api.v1.admin.users.get(selected.id);
      setDetail(d);
    } catch (e: any) { alert(e.message); } finally { setNoteLoading(false); }
  };

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <Users size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Users</h1>
        <span style={{ marginLeft: 'auto', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>{total.toLocaleString()} total</span>
      </div>

      <div className="split-layout">
        {/* List panel */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ position: 'relative', marginBottom: '1rem' }}>
            <Search size={15} style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
            <input
              value={search} onChange={e => setSearch(e.target.value)}
              placeholder="Search email or name…"
              style={{ width: '100%', paddingLeft: '2.25rem', paddingRight: '0.75rem', paddingTop: '0.6rem', paddingBottom: '0.6rem', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '8px', color: 'var(--text-primary)', fontSize: '0.875rem', boxSizing: 'border-box' }}
            />
          </div>

          {loading ? (
            <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}><RefreshCw size={18} className="spin" /></div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
              {users.map(u => (
                <div
                  key={u.id}
                  onClick={() => openDetail(u)}
                  className="glass-card"
                  style={{ padding: '0.9rem 1rem', cursor: 'pointer', border: selected?.id === u.id ? '1.5px solid var(--accent-primary)' : '1px solid var(--border-glass)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.75rem' }}
                >
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontWeight: 600, fontSize: '0.875rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{u.email}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.2rem', display: 'flex', gap: '0.75rem' }}>
                      <span>{u.plan_slug ?? 'free'}</span>
                      <span>⚡{(u.wallet_balance || 0).toLocaleString()} cr</span>
                      <span>{formatTs(u.created_at)}</span>
                    </div>
                  </div>
                  <ChevronRight size={15} style={{ color: 'var(--text-secondary)', flexShrink: 0 }} />
                </div>
              ))}
            </div>
          )}

          {totalPages > 1 && (
            <div style={{ display: 'flex', justifyContent: 'center', gap: '0.5rem', marginTop: '1rem' }}>
              <button onClick={() => load(page - 1)} disabled={page === 1} className="btn-secondary" style={{ padding: '0.4rem 0.9rem', fontSize: '0.8rem' }}>← Prev</button>
              <span style={{ color: 'var(--text-secondary)', lineHeight: '2', fontSize: '0.8rem' }}>{page}/{totalPages}</span>
              <button onClick={() => load(page + 1)} disabled={page === totalPages} className="btn-secondary" style={{ padding: '0.4rem 0.9rem', fontSize: '0.8rem' }}>Next →</button>
            </div>
          )}
        </div>

        {/* Detail panel */}
        {selected && (
          <div className="glass-card" style={{ width: '340px', flexShrink: 0, padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '1rem', alignSelf: 'flex-start' }}>
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.95rem', marginBottom: '0.25rem' }}>{selected.email}</div>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>ID #{selected.id} · {selected.role}</div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              {[
                { label: 'Plan', value: detail?.plan_slug ?? '—' },
                { label: 'Balance', value: `${(detail?.wallet_balance ?? 0).toLocaleString()} cr` },
                { label: 'Subscription', value: detail?.subscription_status ?? '—' },
                { label: 'Type', value: detail?.subscription_type ?? '—' },
              ].map(f => (
                <div key={f.label} style={{ background: 'rgba(255,255,255,0.04)', borderRadius: '8px', padding: '0.5rem 0.75rem' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>{f.label}</div>
                  <div style={{ fontSize: '0.875rem', fontWeight: 600, marginTop: '0.1rem' }}>{f.value}</div>
                </div>
              ))}
            </div>

            {/* Adjust credits */}
            <div>
              <div style={{ fontSize: '0.78rem', fontWeight: 600, marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Adjust Credits</div>
              <div style={{ display: 'flex', gap: '0.4rem', marginBottom: '0.4rem' }}>
                <button onClick={() => setAdjustAmount(v => v - 1000)} style={{ padding: '0.35rem 0.65rem', background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: '6px', color: '#f87171', cursor: 'pointer' }}><Minus size={12} /></button>
                <input
                  type="number" value={adjustAmount} onChange={e => setAdjustAmount(Number(e.target.value))}
                  style={{ flex: 1, background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '6px', color: 'var(--text-primary)', padding: '0.35rem 0.5rem', fontSize: '0.875rem', textAlign: 'center' }}
                />
                <button onClick={() => setAdjustAmount(v => v + 1000)} style={{ padding: '0.35rem 0.65rem', background: 'rgba(34,197,94,0.1)', border: '1px solid rgba(34,197,94,0.3)', borderRadius: '6px', color: '#4ade80', cursor: 'pointer' }}><Plus size={12} /></button>
              </div>
              <input
                value={adjustReason} onChange={e => setAdjustReason(e.target.value)}
                placeholder="Reason (required)"
                style={{ width: '100%', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '6px', color: 'var(--text-primary)', padding: '0.35rem 0.6rem', fontSize: '0.82rem', boxSizing: 'border-box', marginBottom: '0.4rem' }}
              />
              <button onClick={handleAdjust} disabled={adjustLoading || !adjustReason.trim()} className="btn-primary" style={{ width: '100%', padding: '0.45rem', fontSize: '0.82rem' }}>
                {adjustLoading ? 'Saving…' : `Apply ${adjustAmount >= 0 ? '+' : ''}${adjustAmount} credits`}
              </button>
            </div>

            {/* Support notes */}
            <div>
              <div style={{ fontSize: '0.78rem', fontWeight: 600, marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Support Notes</div>
              <div style={{ display: 'flex', gap: '0.4rem', marginBottom: '0.5rem' }}>
                <input value={note} onChange={e => setNote(e.target.value)} placeholder="Add note…" style={{ flex: 1, background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '6px', color: 'var(--text-primary)', padding: '0.35rem 0.6rem', fontSize: '0.82rem' }} />
                <button onClick={handleAddNote} disabled={noteLoading || !note.trim()} className="btn-primary" style={{ padding: '0.35rem 0.75rem', fontSize: '0.82rem' }}>Add</button>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', maxHeight: '160px', overflowY: 'auto' }}>
                {detail?.support_notes?.map((n: any) => (
                  <div key={n.id} style={{ background: 'rgba(255,255,255,0.04)', borderRadius: '6px', padding: '0.5rem 0.6rem', fontSize: '0.78rem' }}>
                    <div style={{ color: 'var(--text-primary)' }}>{n.note}</div>
                    <div style={{ color: 'var(--text-secondary)', marginTop: '0.2rem' }}>{formatTs(n.created_at)}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
