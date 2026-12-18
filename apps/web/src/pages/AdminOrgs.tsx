import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { Building2 } from 'lucide-react';
import { useAuth } from '../contexts/auth';
import { Navigate } from 'react-router-dom';

interface AdminOrg {
  id: number;
  name: string;
  slug: string;
  owner_email: string;
  plan_slug: string;
  wallet_balance: number;
  created_at: number;
  member_count: number;
}

export default function AdminOrgs() {
  const { user } = useAuth();
  const [orgs, setOrgs] = useState<AdminOrg[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (user?.role !== 'admin') return;
    let active = true;
    setLoading(true);
    setError('');
    api.v1.admin.orgs.list()
      .then(res => { if (active) setOrgs(res.orgs); })
      .catch((error: unknown) => {
        if (active) setError(error instanceof Error ? error.message : 'Failed to load organizations');
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [user?.role]);

  if (user?.role !== 'admin') return <Navigate to="/dashboard" replace />;

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <div>
          <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <Building2 size={24} style={{ color: 'var(--accent-primary)' }} />
            Organizations
          </h1>
          <p style={{ margin: '0.25rem 0 0 0', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Manage business accounts and their shared wallets.
          </p>
        </div>
      </div>

      {error && (
        <div style={{ background: 'rgba(239,68,68,0.1)', color: '#ef4444', padding: '1rem', borderRadius: '8px', marginBottom: '1.5rem', border: '1px solid rgba(239,68,68,0.2)' }}>
          {error}
        </div>
      )}

      <div className="glass-card" style={{ overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>
        ) : (
          <div className="table-responsive">
            <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>ORGANIZATION</th>
                  <th style={{ textAlign: 'left', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>OWNER</th>
                  <th style={{ textAlign: 'left', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>PLAN</th>
                  <th style={{ textAlign: 'right', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>MEMBERS</th>
                  <th style={{ textAlign: 'right', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>WALLET</th>
                </tr>
              </thead>
              <tbody>
                {orgs.map(o => (
                  <tr key={o.id} style={{ borderBottom: '1px solid var(--border-glass)' }}>
                    <td style={{ padding: '1rem' }}>
                      <div style={{ fontWeight: 500 }}>{o.name}</div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{o.slug}</div>
                    </td>
                    <td style={{ padding: '1rem', fontSize: '0.9rem' }}>{o.owner_email}</td>
                    <td style={{ padding: '1rem' }}>
                      <span style={{ padding: '0.2rem 0.5rem', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', fontSize: '0.85rem' }}>
                        {o.plan_slug || 'None'}
                      </span>
                    </td>
                    <td style={{ padding: '1rem', textAlign: 'right', fontSize: '0.9rem' }}>{o.member_count}</td>
                    <td style={{ padding: '1rem', textAlign: 'right', fontWeight: 600, color: 'var(--accent-primary)' }}>
                      {o.wallet_balance.toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
