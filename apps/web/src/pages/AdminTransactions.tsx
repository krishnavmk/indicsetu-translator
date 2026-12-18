import { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../api/client';
import { Wallet } from 'lucide-react';

function formatTs(ts: number) { return new Date(ts * 1000).toLocaleString('en-IN', { dateStyle: 'short', timeStyle: 'short' }); }

export default function AdminTransactions() {
  const [txns, setTxns] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [txType, setTxType] = useState('');
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const requestId = useRef({ value: 0 });
  const PAGE_SIZE = 50;

  const load = useCallback(async (p = 1) => {
    const id = ++requestId.current.value;
    setError('');
    setLoading(true);
    try {
      const res = await api.v1.admin.transactions.list({ page: p, page_size: PAGE_SIZE, tx_type: txType || undefined, user_email: email || undefined });
      if (id !== requestId.current.value) return;
      setTxns(res.transactions); setTotal(res.total); setPage(p);
    } catch (error: unknown) {
      if (id === requestId.current.value) setError(error instanceof Error ? error.message : 'Unable to load records');
    } finally { if (id === requestId.current.value) setLoading(false); }
  }, [txType, email]);

  useEffect(() => {
    const counter = requestId.current;
    void load(1);
    return () => { counter.value++; };
  }, [load]);

  const TX_TYPES = ['', 'MONTHLY_GRANT', 'ANNUAL_GRANT', 'MANUAL_ADJUSTMENT', 'TOPUP', 'TRANSLATION_USAGE'];

  return (
    <div>
      {error && <p role="alert">{error}</p>}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <Wallet size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Credit Ledger</h1>
        <span style={{ marginLeft: 'auto', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>{total.toLocaleString()} transactions</span>
      </div>

      <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
        <input value={email} onChange={e => setEmail(e.target.value)} placeholder="Filter by email…" style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '8px', color: 'var(--text-primary)', padding: '0.5rem 0.75rem', fontSize: '0.875rem', minWidth: '200px' }} />
        <select value={txType} onChange={e => setTxType(e.target.value)} style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '8px', color: 'var(--text-primary)', padding: '0.5rem 0.75rem', fontSize: '0.875rem' }}>
          {TX_TYPES.map(t => <option key={t} value={t}>{t || 'All types'}</option>)}
        </select>
      </div>

      <div className="glass-card" style={{ padding: '0', overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem' }}>
          <thead>
            <tr style={{ background: 'rgba(255,255,255,0.04)', color: 'var(--text-secondary)' }}>
              {['User', 'Type', 'Amount', 'Balance After', 'Description', 'Date'].map(h => (
                <th key={h} style={{ padding: '0.65rem 0.9rem', textAlign: 'left', fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? <tr><td colSpan={6} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>Loading…</td></tr>
              : txns.map(t => (
                <tr key={t.id} style={{ borderTop: '1px solid var(--border-glass)' }}>
                  <td style={{ padding: '0.65rem 0.9rem', maxWidth: '150px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{t.user_email ?? '—'}</td>
                  <td style={{ padding: '0.65rem 0.9rem', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>{t.type}</td>
                  <td style={{ padding: '0.65rem 0.9rem', fontWeight: 700, color: t.amount > 0 ? '#22c55e' : '#f59e0b' }}>{t.amount > 0 ? '+' : ''}{t.amount.toLocaleString()}</td>
                  <td style={{ padding: '0.65rem 0.9rem' }}>{t.balance_after.toLocaleString()}</td>
                  <td style={{ padding: '0.65rem 0.9rem', color: 'var(--text-secondary)', maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{t.description || '—'}</td>
                  <td style={{ padding: '0.65rem 0.9rem', color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}>{formatTs(t.created_at)}</td>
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
