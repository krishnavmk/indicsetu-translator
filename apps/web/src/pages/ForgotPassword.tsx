import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import { Mail, ArrowLeft, CheckCircle2 } from 'lucide-react';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true); setError(null);
    try {
      await api.v1.auth.forgotPassword(email);
      setSent(true);
    } catch (err: any) {
      setError(err.message || 'Something went wrong');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--bg-primary)', padding: '1rem' }}>
      <div className="glass-card" style={{ width: '100%', maxWidth: '420px', padding: '2.5rem' }}>
        <div className="text-gradient" style={{ fontSize: '1.4rem', fontWeight: 800, textAlign: 'center', marginBottom: '0.5rem' }}>IndicSetu</div>

        {sent ? (
          <div style={{ textAlign: 'center' }}>
            <CheckCircle2 size={48} style={{ color: '#22c55e', margin: '1.5rem auto 1rem' }} />
            <h2 style={{ margin: '0 0 0.5rem', fontWeight: 700 }}>Check the local API logs</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', margin: '0 0 1.5rem' }}>
              If <strong>{email}</strong> exists in the local development database, a reset token was generated in the API logs.
            </p>
            <Link to="/login" style={{ color: 'var(--accent-primary)', textDecoration: 'none', fontSize: '0.875rem' }}>
              ← Back to login
            </Link>
          </div>
        ) : (
          <>
            <h2 style={{ textAlign: 'center', margin: '0 0 0.5rem', fontWeight: 700 }}>Forgot password?</h2>
            <p style={{ textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.875rem', margin: '0 0 2rem' }}>
              Local development only: enter your email to generate a reset token in the API logs.
            </p>

            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div style={{ position: 'relative' }}>
                <Mail size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
                <input
                  type="email" required value={email} onChange={e => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  style={{ width: '100%', paddingLeft: '2.5rem', paddingRight: '0.875rem', paddingTop: '0.75rem', paddingBottom: '0.75rem', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '8px', color: 'var(--text-primary)', fontSize: '0.9rem', boxSizing: 'border-box' }}
                />
              </div>

              {error && <div style={{ color: '#f87171', fontSize: '0.85rem', background: 'rgba(239,68,68,0.1)', padding: '0.65rem', borderRadius: '8px' }}>{error}</div>}

              <button type="submit" disabled={loading} className="btn-primary" style={{ width: '100%', padding: '0.85rem' }}>
                {loading ? 'Sending…' : 'Send Reset Link'}
              </button>
            </form>

            <div style={{ textAlign: 'center', marginTop: '1.5rem', fontSize: '0.875rem' }}>
              <Link to="/login" style={{ color: 'var(--text-secondary)', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: '0.4rem' }}>
                <ArrowLeft size={14} /> Back to login
              </Link>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
