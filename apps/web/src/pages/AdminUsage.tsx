import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { Zap } from 'lucide-react';

function formatTs(ts: number) { return new Date(ts * 1000).toLocaleString('en-IN', { dateStyle: 'short', timeStyle: 'short' }); }

export default function AdminUsage() {
  const [logs, setLogs] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [agg, setAgg] = useState<any>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const PAGE_SIZE = 50;

  const load = async (p = 1) => {
    setLoading(true);
    try {
      const res = await api.v1.admin.usage.list({ page: p, page_size: PAGE_SIZE });
      setLogs(res.logs); setTotal(res.total); setAgg(res.aggregates); setPage(p);
    } finally { setLoading(false); }
  };

  useEffect(() => { load(1); }, []);

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <Zap size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>AI Usage Logs</h1>
      </div>

      {/* Aggregate row */}
      {agg && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.75rem', marginBottom: '1.5rem' }}>
          {[
            { label: 'Total Requests', value: agg.total_requests?.toLocaleString() },
            { label: 'Total Tokens', value: agg.total_tokens?.toLocaleString() },
            { label: 'Total Credits', value: agg.total_credits?.toLocaleString() },
            { label: 'Avg Latency', value: `${agg.avg_processing_ms}ms` },
          ].map(c => (
            <div key={c.label} className="glass-card" style={{ padding: '0.9rem 1rem' }}>
              <div style={{ fontSize: '1.3rem', fontWeight: 700, color: 'var(--accent-primary)' }}>{c.value}</div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.15rem' }}>{c.label}</div>
            </div>
          ))}
        </div>
      )}

      <div className="glass-card" style={{ padding: '0', overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.83rem' }}>
          <thead>
            <tr style={{ background: 'rgba(255,255,255,0.04)', color: 'var(--text-secondary)' }}>
              {['User', 'Model', 'Src→Tgt', 'In', 'Out', 'Credits', 'Latency', 'Status', 'Date'].map(h => (
                <th key={h} style={{ padding: '0.65rem 0.75rem', textAlign: 'left', fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? <tr><td colSpan={9} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>Loading…</td></tr>
              : logs.map(l => (
                <tr key={l.id} style={{ borderTop: '1px solid var(--border-glass)' }}>
                  <td style={{ padding: '0.6rem 0.75rem', maxWidth: '130px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{l.user_email ?? '—'}</td>
                  <td style={{ padding: '0.6rem 0.75rem', fontSize: '0.72rem', color: 'var(--text-secondary)' }}>{l.model?.split('/').pop()}</td>
                  <td style={{ padding: '0.6rem 0.75rem', fontSize: '0.75rem' }}>{l.source_lang?.split('_')[0]} → {l.target_lang?.split('_')[0]}</td>
                  <td style={{ padding: '0.6rem 0.75rem' }}>{l.input_tokens?.toLocaleString()}</td>
                  <td style={{ padding: '0.6rem 0.75rem' }}>{l.output_tokens?.toLocaleString()}</td>
                  <td style={{ padding: '0.6rem 0.75rem', color: '#f59e0b' }}>{l.credits_charged?.toLocaleString()}</td>
                  <td style={{ padding: '0.6rem 0.75rem' }}>{l.processing_ms}ms</td>
                  <td style={{ padding: '0.6rem 0.75rem', color: l.status === 'success' ? '#22c55e' : '#f87171' }}>{l.status}</td>
                  <td style={{ padding: '0.6rem 0.75rem', color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}>{formatTs(l.created_at)}</td>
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
