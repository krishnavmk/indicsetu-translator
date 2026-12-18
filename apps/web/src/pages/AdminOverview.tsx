import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { BarChart3, Users, Zap, TrendingUp, CreditCard } from 'lucide-react';

function StatCard({ label, value, sub, icon, color }: { label: string; value: string | number; sub?: string; icon: React.ReactNode; color: string }) {
  return (
    <div className="glass-card" style={{ padding: '1.25rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
        <div style={{ color, opacity: 0.9 }}>{icon}</div>
      </div>
      <div style={{ fontSize: '1.8rem', fontWeight: 800, color }}>{value}</div>
      <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: '0.25rem' }}>{label}</div>
      {sub && <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.1rem' }}>{sub}</div>}
    </div>
  );
}

export default function AdminOverview() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.v1.admin.overview().then(setData).catch(console.error).finally(() => setLoading(false));
  }, []);

  if (loading) return <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-secondary)' }}>Loading…</div>;
  if (!data) return null;

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2rem' }}>
        <BarChart3 size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Admin Overview</h1>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
        <StatCard label="Developers" value={data.total_developers} icon={<Users size={20} />} color="#3b82f6" />
        <StatCard label="Active Subscriptions" value={data.active_subscriptions} icon={<CreditCard size={20} />} color="#22c55e" />
        <StatCard label="MRR" value={`₹${data.mrr_inr?.toLocaleString()}`} sub={`ARR ₹${data.arr_inr?.toLocaleString()}`} icon={<TrendingUp size={20} />} color="#f59e0b" />
        <StatCard label="Organisations" value={data.total_orgs} icon={<Zap size={20} />} color="#a855f7" />
      </div>

      {/* Daily requests chart (simple bars) */}
      <div className="glass-card" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
        <h2 style={{ margin: '0 0 1rem', fontSize: '1rem', fontWeight: 600 }}>Requests — Last 30 Days</h2>
        {data.daily_requests_30d?.length === 0 ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>No data yet.</div>
        ) : (
          <div style={{ display: 'flex', alignItems: 'flex-end', gap: '3px', height: '80px' }}>
            {data.daily_requests_30d?.map((d: any) => {
              const max = Math.max(...data.daily_requests_30d.map((x: any) => x.requests), 1);
              const h = Math.max(4, (d.requests / max) * 80);
              return (
                <div key={d.date} title={`${d.date}: ${d.requests} requests`}
                  style={{ flex: 1, height: `${h}px`, background: 'var(--accent-primary)', borderRadius: '3px 3px 0 0', opacity: 0.8, minWidth: '4px' }} />
              );
            })}
          </div>
        )}
      </div>

      {/* Plan breakdown */}
      <div className="glass-card" style={{ padding: '1.5rem' }}>
        <h2 style={{ margin: '0 0 1rem', fontSize: '1rem', fontWeight: 600 }}>Active Subscriptions by Plan</h2>
        {data.plan_breakdown?.length === 0 ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>No active subscriptions.</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {data.plan_breakdown?.map((p: any) => (
              <div key={p.plan} style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <div style={{ width: '140px', fontSize: '0.85rem', color: 'var(--text-primary)', fontWeight: 600 }}>{p.plan}</div>
                <div style={{ flex: 1, height: '10px', background: 'rgba(255,255,255,0.08)', borderRadius: '99px', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${(p.count / (data.active_subscriptions || 1)) * 100}%`, background: 'var(--accent-primary)', borderRadius: '99px' }} />
                </div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', minWidth: '28px', textAlign: 'right' }}>{p.count}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
