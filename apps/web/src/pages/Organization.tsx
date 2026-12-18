import { useState } from 'react';
import { useAuth } from '../contexts/auth';
import { api } from '../api/client';
import { Building2, Users, ArrowRight, Wallet } from 'lucide-react';
import { NavLink } from 'react-router-dom';

export default function Organization() {
  const { user, refreshUser } = useAuth();
  const [creating, setCreating] = useState(false);
  const [orgName, setOrgName] = useState('');
  const [error, setError] = useState('');

  if (!user) return null;

  // If user is on business plan but has no org yet
  if (user.subscription_type === 'business' && !user.org_id) {
    const handleCreate = async (e: React.FormEvent) => {
      e.preventDefault();
      if (!orgName.trim()) return;
      setCreating(true);
      setError('');
      try {
        await api.v1.orgs.create({ name: orgName.trim() });
        await refreshUser();
      } catch (e: any) {
        setError(e.message || 'Failed to create organization');
      } finally {
        setCreating(false);
      }
    };

    return (
      <div style={{ maxWidth: '600px', margin: '0 auto', paddingTop: '2rem' }}>
        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <Building2 size={48} style={{ color: 'var(--accent-primary)', marginBottom: '1rem' }} />
          <h1 style={{ margin: 0, fontSize: '1.8rem', fontWeight: 700 }}>Setup your Organization</h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem' }}>
            You are on a Business plan. Create an organization to share your wallet balance and API keys with your team.
          </p>
        </div>

        <div className="glass-card" style={{ padding: '2rem' }}>
          {error && (
            <div style={{ background: 'rgba(239,68,68,0.1)', color: '#ef4444', padding: '1rem', borderRadius: '8px', marginBottom: '1.5rem', border: '1px solid rgba(239,68,68,0.2)' }}>
              {error}
            </div>
          )}
          <form onSubmit={handleCreate} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.9rem', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Organization Name</label>
              <input 
                className="input-field" 
                placeholder="e.g. Acme Corp" 
                value={orgName} 
                onChange={e => setOrgName(e.target.value)} 
                required 
              />
            </div>
            <button type="submit" className="btn-primary" disabled={creating || !orgName.trim()} style={{ width: '100%', padding: '0.75rem' }}>
              {creating ? 'Creating...' : 'Create Organization'}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // If user has an org
  if (user.org_id) {
    return (
      <div style={{ maxWidth: '800px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2rem' }}>
          <Building2 size={24} style={{ color: 'var(--accent-primary)' }} />
          <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>{user.org_name || 'Organization'}</h1>
          <span style={{ fontSize: '0.8rem', padding: '0.2rem 0.6rem', background: 'rgba(59, 130, 246, 0.1)', color: 'var(--accent-primary)', borderRadius: '1rem', fontWeight: 600 }}>
            {user.org_role?.toUpperCase()}
          </span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
          
          <div className="glass-card" style={{ padding: '2rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', color: 'var(--text-secondary)', marginBottom: '1rem' }}>
              <Wallet size={20} />
              <span style={{ fontWeight: 600 }}>Shared Wallet Balance</span>
            </div>
            <div style={{ fontSize: '2.5rem', fontWeight: 800, color: 'var(--accent-primary)' }}>
              {user.wallet_balance.toLocaleString()} <span style={{ fontSize: '1rem', color: 'var(--text-secondary)', fontWeight: 400 }}>credits</span>
            </div>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '0.5rem' }}>
              All team members and API keys draw from this shared balance.
            </p>
          </div>

          <div className="glass-card" style={{ padding: '2rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', color: 'var(--text-secondary)', marginBottom: '1rem' }}>
                <Users size={20} />
                <span style={{ fontWeight: 600 }}>Team Members</span>
              </div>
              <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                Manage who has access to your organization's API keys and billing.
              </p>
            </div>
            <NavLink to="/dashboard/org/members" className="btn-secondary" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem', textDecoration: 'none', padding: '0.75rem', marginTop: '1rem' }}>
              Manage Team <ArrowRight size={16} />
            </NavLink>
          </div>

        </div>

      </div>
    );
  }

  // Not on business plan and no org
  return (
    <div className="glass-card" style={{ padding: '3rem', textAlign: 'center' }}>
      <Building2 size={48} style={{ color: 'var(--text-secondary)', margin: '0 auto 1rem', opacity: 0.5 }} />
      <h2 style={{ margin: '0 0 1rem 0' }}>Organizations are for Business Plans</h2>
      <p style={{ color: 'var(--text-secondary)', maxWidth: '500px', margin: '0 auto 2rem' }}>
        Upgrade to a Business or Enterprise plan to create an organization, invite team members, and share API keys and wallet balances.
      </p>
      <NavLink to="/dashboard/billing" className="btn-primary" style={{ textDecoration: 'none', display: 'inline-block' }}>
        View Plans
      </NavLink>
    </div>
  );
}
