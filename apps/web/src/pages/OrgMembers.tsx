import { useState, useEffect, useCallback, useRef } from 'react';
import { useAuth } from '../contexts/auth';
import { api } from '../api/client';
import type { OrgMember } from '../api/client';
import { Users, Mail, UserPlus, Shield, User, Trash2, ArrowLeft } from 'lucide-react';
import { NavLink } from 'react-router-dom';

export default function OrgMembers() {
  const { user } = useAuth();
  const [members, setMembers] = useState<OrgMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Invite form
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'admin' | 'member'>('member');
  const [inviting, setInviting] = useState(false);
  const [inviteMsg, setInviteMsg] = useState('');

  const canManage = user?.org_role === 'owner' || user?.org_role === 'admin';

  const requestId = useRef({ value: 0 });
  const orgId = user?.org_id;
  const fetchMembers = useCallback(async () => {
    const id = ++requestId.current.value;
    if (!orgId) { setMembers([]); setLoading(false); return; }
    setLoading(true);
    setError('');
    try {
      const res = await api.v1.orgs.members(orgId);
      if (id !== requestId.current.value) return;
      setMembers(res.members);
    } catch (e: any) {
      if (id === requestId.current.value) setError(e.message || 'Failed to load team members');
    } finally {
      if (id === requestId.current.value) setLoading(false);
    }
  }, [orgId]);

  useEffect(() => {
    const counter = requestId.current;
    void fetchMembers();
    return () => { counter.value++; };
  }, [fetchMembers]);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user?.org_id || !inviteEmail.trim()) return;
    setInviting(true);
    setInviteMsg('');
    setError('');
    try {
      await api.v1.orgs.invite(user.org_id, { email: inviteEmail.trim(), role: inviteRole });
      setInviteMsg(`Successfully invited ${inviteEmail}`);
      setInviteEmail('');
      await fetchMembers();
    } catch (e: any) {
      setError(e.message || 'Failed to invite user');
    } finally {
      setInviting(false);
    }
  };

  const handleRemove = async (targetUserId: number) => {
    if (!user?.org_id) return;
    if (!confirm('Are you sure you want to remove this user from the organization?')) return;
    try {
      await api.v1.orgs.remove(user.org_id, targetUserId);
      await fetchMembers();
    } catch (e: any) {
      setError(e.message || 'Failed to remove user');
    }
  };

  if (!user || !user.org_id) {
    return <div style={{ padding: '2rem' }}>You do not have an active organization.</div>;
  }

  return (
    <div style={{ maxWidth: '900px' }}>
      <div style={{ marginBottom: '2rem' }}>
        <NavLink to="/dashboard/org" style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem', color: 'var(--text-secondary)', textDecoration: 'none', fontSize: '0.9rem', marginBottom: '1rem' }}>
          <ArrowLeft size={16} /> Back to Organization
        </NavLink>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <Users size={24} style={{ color: 'var(--accent-primary)' }} />
          <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Team Members</h1>
        </div>
      </div>

      {error && (
        <div style={{ background: 'rgba(239,68,68,0.1)', color: '#ef4444', padding: '1rem', borderRadius: '8px', marginBottom: '1.5rem', border: '1px solid rgba(239,68,68,0.2)' }}>
          {error}
        </div>
      )}

      {/* Invite form */}
      {canManage && (
        <div className="glass-card" style={{ padding: '1.5rem', marginBottom: '2rem' }}>
          <h3 style={{ fontSize: '1.1rem', margin: '0 0 1rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <UserPlus size={18} /> Invite Team Member
          </h3>
          {inviteMsg && <div style={{ color: '#10b981', fontSize: '0.9rem', marginBottom: '1rem' }}>✓ {inviteMsg}</div>}
          <form onSubmit={handleInvite} style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end', flexWrap: 'wrap' }}>
            <div style={{ flex: '2 1 200px' }}>
              <label style={{ display: 'block', fontSize: '0.85rem', marginBottom: '0.4rem', color: 'var(--text-secondary)' }}>Email Address</label>
              <input 
                className="input-field" 
                type="email" 
                placeholder="colleague@company.com" 
                value={inviteEmail} 
                onChange={e => setInviteEmail(e.target.value)} 
                required 
                style={{ marginBottom: 0 }}
              />
            </div>
            <div style={{ flex: '1 1 120px' }}>
              <label style={{ display: 'block', fontSize: '0.85rem', marginBottom: '0.4rem', color: 'var(--text-secondary)' }}>Role</label>
              <select className="input-field" value={inviteRole} onChange={e => setInviteRole(e.target.value as any)} style={{ marginBottom: 0 }}>
                <option value="member">Member</option>
                <option value="admin">Admin</option>
              </select>
            </div>
            <button type="submit" className="btn-primary" disabled={inviting || !inviteEmail.trim()} style={{ whiteSpace: 'nowrap' }}>
              {inviting ? 'Inviting...' : 'Send Invite'}
            </button>
          </form>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '0.75rem', marginBottom: 0 }}>
            Users must create an account with IndicSetu first before you can invite them.
          </p>
        </div>
      )}

      {/* Members list */}
      <div className="glass-card" style={{ overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-secondary)' }}>Loading members...</div>
        ) : (
          <div className="table-responsive">
            <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>USER</th>
                  <th style={{ textAlign: 'left', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>ROLE</th>
                  <th style={{ textAlign: 'left', padding: '1rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem' }}>JOINED</th>
                  {canManage && <th style={{ textAlign: 'right', padding: '1rem', borderBottom: '1px solid var(--border-glass)' }}></th>}
                </tr>
              </thead>
              <tbody>
                {members.map(m => (
                  <tr key={m.user_id} style={{ borderBottom: '1px solid var(--border-glass)' }}>
                    <td style={{ padding: '1rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <div style={{ width: '32px', height: '32px', borderRadius: '50%', background: 'rgba(255,255,255,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <Mail size={16} />
                        </div>
                        <div>
                          <div style={{ fontWeight: 500 }}>{m.name || 'Anonymous User'}</div>
                          <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{m.email}</div>
                        </div>
                      </div>
                    </td>
                    <td style={{ padding: '1rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.9rem' }}>
                        {m.role === 'owner' && <Shield size={14} style={{ color: '#f59e0b' }} />}
                        {m.role === 'admin' && <Shield size={14} style={{ color: 'var(--accent-primary)' }} />}
                        {m.role === 'member' && <User size={14} style={{ color: 'var(--text-secondary)' }} />}
                        <span style={{ textTransform: 'capitalize' }}>{m.role}</span>
                      </div>
                    </td>
                    <td style={{ padding: '1rem', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                      {new Date(m.joined_at * 1000).toLocaleDateString()}
                    </td>
                    {canManage && (
                      <td style={{ padding: '1rem', textAlign: 'right' }}>
                        {m.role !== 'owner' && m.user_id !== user.id && (
                          <button 
                            onClick={() => handleRemove(m.user_id)}
                            className="btn-secondary"
                            style={{ padding: '0.4rem 0.6rem', color: '#ef4444', borderColor: 'rgba(239,68,68,0.2)', background: 'transparent' }}
                            title="Remove user"
                          >
                            <Trash2 size={16} />
                          </button>
                        )}
                      </td>
                    )}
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
