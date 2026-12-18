import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { Key, Copy, Plus, Trash2, CheckCircle2, Clock, Activity, Power, PowerOff } from 'lucide-react';

interface ApiKey {
  key: string;
  name: string;
  is_active: boolean;
  last_used_at: number | null;
  created_at: number;
  usage: number;
  total_requests: number;
}

export default function Keys() {
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [newKeyName, setNewKeyName] = useState('');
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [error, setError] = useState('');

  const fetchKeys = async () => {
    try {
      const res = await api.v1.apiKeys.list() as { api_keys: ApiKey[] };
      setKeys(res.api_keys);
    } catch (e: any) {
      setError(e.message || 'Failed to load API keys');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchKeys();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newKeyName.trim()) return;
    setCreating(true);
    setError('');
    try {
      await api.v1.apiKeys.create({ name: newKeyName.trim() });
      setNewKeyName('');
      await fetchKeys();
    } catch (e: any) {
      setError(e.message || 'Failed to create key');
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (key: string) => {
    if (!confirm('Are you sure you want to delete this key? This will immediately break any integrations using it.')) return;
    try {
      await api.v1.apiKeys.delete(key);
      await fetchKeys();
    } catch (e: any) {
      setError(e.message || 'Failed to delete key');
    }
  };

  const handleToggle = async (key: string, currentStatus: boolean) => {
    try {
      await api.v1.apiKeys.update(key, { is_active: !currentStatus });
      await fetchKeys();
    } catch (e: any) {
      setError(e.message || 'Failed to update key');
    }
  };

  const handleCopy = (key: string) => {
    navigator.clipboard.writeText(key);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const formatTs = (ts: number | null) => {
    if (!ts) return 'Never';
    return new Date(ts * 1000).toLocaleDateString(undefined, {
      year: 'numeric', month: 'short', day: 'numeric'
    });
  };

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <Key size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>API Keys</h1>
      </div>

      <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', lineHeight: 1.6, maxWidth: '800px' }}>
        These keys allow you to authenticate API requests. They draw from your shared organizational wallet balance. Do not share your API keys in publicly accessible areas such as GitHub or client-side code.
      </p>

      {error && (
        <div style={{ background: 'rgba(239,68,68,0.1)', color: '#ef4444', padding: '1rem', borderRadius: '8px', marginBottom: '1.5rem', border: '1px solid rgba(239,68,68,0.2)' }}>
          {error}
        </div>
      )}

      {/* Create form */}
      <div className="glass-card" style={{ padding: '1.5rem', marginBottom: '2.5rem' }}>
        <h3 style={{ fontSize: '1.1rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Plus size={18} /> Create new API key
        </h3>
        <form onSubmit={handleCreate} style={{ display: 'flex', gap: '1rem', alignItems: 'flex-start' }}>
          <div style={{ flex: 1 }}>
            <input
              className="input-field"
              placeholder="Type a name for your new key here..."
              value={newKeyName}
              onChange={e => setNewKeyName(e.target.value)}
              style={{ marginBottom: 0 }}
            />
          </div>
          <button type="submit" className="btn-primary" disabled={creating || !newKeyName.trim()} style={{ whiteSpace: 'nowrap' }}>
            {creating ? 'Creating...' : 'Create Key'}
          </button>
        </form>
      </div>

      {/* List */}
      <h3 style={{ fontSize: '1.1rem', marginBottom: '1rem' }}>Active Keys</h3>
      
      {loading ? (
        <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-secondary)' }}>Loading...</div>
      ) : keys.length === 0 ? (
        <div className="glass-card" style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-secondary)' }}>
          You don't have any API keys yet. Create one above to get started.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {keys.map(k => (
            <div key={k.key} className="glass-card" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem', opacity: k.is_active ? 1 : 0.6 }}>
              
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
                <div>
                  <h4 style={{ margin: '0 0 0.25rem 0', fontSize: '1.1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    {k.name}
                    {!k.is_active && <span style={{ fontSize: '0.7rem', padding: '0.1rem 0.4rem', background: 'rgba(239,68,68,0.1)', color: '#ef4444', borderRadius: '4px' }}>Revoked</span>}
                  </h4>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.75rem' }}>
                    <code style={{ background: 'rgba(0,0,0,0.3)', padding: '0.4rem 0.75rem', borderRadius: '6px', color: 'var(--accent-primary)', fontSize: '0.9rem', border: '1px solid var(--border-glass)' }}>
                      {k.key}
                    </code>
                    <button 
                      onClick={() => handleCopy(k.key)}
                      className="btn-secondary"
                      style={{ padding: '0.4rem 0.6rem', border: 'none', display: 'flex', alignItems: 'center', gap: '0.25rem' }}
                      title="Copy Key"
                    >
                      {copiedKey === k.key ? <CheckCircle2 size={16} color="var(--accent-primary)" /> : <Copy size={16} />}
                    </button>
                  </div>
                </div>

                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button 
                    onClick={() => handleToggle(k.key, k.is_active)}
                    className="btn-secondary"
                    style={{ padding: '0.5rem 0.75rem', display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.85rem' }}
                  >
                    {k.is_active ? <><PowerOff size={14} /> Revoke</> : <><Power size={14} /> Restore</>}
                  </button>
                  <button 
                    onClick={() => handleDelete(k.key)}
                    className="btn-secondary"
                    style={{ padding: '0.5rem 0.75rem', display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.85rem', color: '#ef4444', borderColor: 'rgba(239,68,68,0.3)' }}
                  >
                    <Trash2 size={14} /> Delete
                  </button>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '2rem', borderTop: '1px solid var(--border-glass)', paddingTop: '1rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                  <Clock size={14} /> Created: {formatTs(k.created_at)}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                  <Activity size={14} /> Last used: {formatTs(k.last_used_at)}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                  <span style={{ color: 'var(--accent-primary)', fontWeight: 600 }}>{k.total_requests.toLocaleString()}</span> requests
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                  <span style={{ color: 'var(--accent-primary)', fontWeight: 600 }}>⚡ {k.usage.toLocaleString()} cr</span> used
                </div>
              </div>
              
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
