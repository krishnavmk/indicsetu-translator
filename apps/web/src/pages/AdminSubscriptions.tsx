import { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../api/client';
import { BadgeDollarSign } from 'lucide-react';

function formatTs(ts: number) { return new Date(ts * 1000).toLocaleDateString('en-IN', { dateStyle: 'medium' }); }

export default function AdminSubscriptions() {
  const [subs, setSubs] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState('active');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const requestId = useRef({ value: 0 });
  const PAGE_SIZE = 30;

  const load = useCallback(async (p = 1) => {
    const id = ++requestId.current.value;
    setError('');
    setLoading(true);
    try {
      const res = await api.v1.admin.subscriptions.list({ status, page: p, page_size: PAGE_SIZE });
      if (id !== requestId.current.value) return;
      setSubs(res.subscriptions); setTotal(res.total); setPage(p);
    } catch (error: unknown) {
      if (id === requestId.current.value) setError(error instanceof Error ? error.message : 'Unable to load records');
    } finally { if (id === requestId.current.value) setLoading(false); }
  }, [status]);

  useEffect(() => {
    const counter = requestId.current;
    void load(1);
    return () => { counter.value++; };
  }, [load]);

  return (
    <div>
      {error && <p role="alert">{error}</p>}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <BadgeDollarSign size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Subscriptions</h1>
        <span style={{ marginLeft: 'auto', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>{total} total</span>
      </div>

      <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
        {['active', 'cancelled', 'expired'].map(s => (
          <button key={s} onClick={() => setStatus(s)} style={{ padding: '0.4rem 1rem', borderRadius: '8px', border: `1px solid ${status === s ? 'var(--accent-primary)' : 'var(--border-glass)'}`, background: status === s ? 'rgba(59,130,246,0.15)' : 'rgba(255,255,255,0.04)', color: status === s ? 'var(--accent-primary)' : 'var(--text-secondary)', cursor: 'pointer', fontSize: '0.85rem' }}>{s}</button>
        ))}
      </div>

      <div className="glass-card" style={{ padding: '0', overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.875rem' }}>
          <thead>
            <tr style={{ background: 'rgba(255,255,255,0.04)', color: 'var(--text-secondary)' }}>
              {['Email', 'Plan', 'Type', 'Cycle', 'Status', 'Period End', 'Created'].map(h => (
                <th key={h} style={{ padding: '0.75rem 1rem', textAlign: 'left', fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={7} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>Loading…</td></tr>
            ) : subs.map(s => (
              <tr key={s.id} style={{ borderTop: '1px solid var(--border-glass)' }}>
                <td style={{ padding: '0.75rem 1rem', maxWidth: '180px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{s.email}</td>
                <td style={{ padding: '0.75rem 1rem' }}>{s.plan_slug}</td>
                <td style={{ padding: '0.75rem 1rem' }}>{s.subscription_type}</td>
                <td style={{ padding: '0.75rem 1rem' }}>{s.billing_cycle}</td>
                <td style={{ padding: '0.75rem 1rem' }}>
                  <span style={{ color: s.status === 'active' ? '#22c55e' : '#f59e0b' }}>{s.status}</span>
                </td>
                <td style={{ padding: '0.75rem 1rem' }}>{s.period_end ? formatTs(s.period_end) : '—'}</td>
                <td style={{ padding: '0.75rem 1rem' }}>{formatTs(s.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {Math.ceil(total / PAGE_SIZE) > 1 && (
        <div style={{ display: 'flex', justifyContent: 'center', gap: '0.5rem', marginTop: '1rem' }}>
          <button onClick={() => load(page - 1)} disabled={page === 1} className="btn-secondary" style={{ padding: '0.4rem 0.9rem', fontSize: '0.8rem' }}>← Prev</button>
          <span style={{ color: 'var(--text-secondary)', lineHeight: '2', fontSize: '0.8rem' }}>{page}/{Math.ceil(total / PAGE_SIZE)}</span>
          <button onClick={() => load(page + 1)} disabled={page === Math.ceil(total / PAGE_SIZE)} className="btn-secondary" style={{ padding: '0.4rem 0.9rem', fontSize: '0.8rem' }}>Next →</button>
        </div>
      )}
    </div>
  );
}
