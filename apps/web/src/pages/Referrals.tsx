import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { Gift, Copy, Check, Share2, Users, IndianRupee } from 'lucide-react';

export default function Referrals() {
  const [data, setData] = useState<{ referral_code: string; total_referred: number; total_earned: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.v1.referrals.get()
      .then(setData)
      .catch((err: any) => setError(err.message || 'Failed to load referral data'))
      .finally(() => setLoading(false));
  }, []);

  const referralUrl = data ? `${window.location.origin}/register?ref=${data.referral_code}` : '';

  const handleCopy = () => {
    if (referralUrl) {
      navigator.clipboard.writeText(referralUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  if (loading) return <div style={{ padding: '3rem', textAlign: 'center' }}>Loading...</div>;

  return (
    <div style={{ paddingBottom: '4rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1rem' }}>
        <Gift size={28} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.75rem', fontWeight: 700 }}>Refer & Earn</h1>
      </div>
      <p style={{ margin: '0 0 2rem 0', color: 'var(--text-secondary)', fontSize: '1rem' }}>
        Invite your network to IndicSetu and earn free API credits!
      </p>

      {error && (
        <div style={{ padding: '1rem', background: 'rgba(239, 68, 68, 0.1)', color: '#ef4444', borderRadius: '8px', marginBottom: '1.5rem' }}>
          {error}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
        {/* Main Invite Card */}
        <div className="glass-card" style={{ padding: '2rem', display: 'flex', flexDirection: 'column', justifyContent: 'center', border: '1px solid rgba(168, 85, 247, 0.3)', background: 'linear-gradient(145deg, rgba(168, 85, 247, 0.05) 0%, rgba(0,0,0,0) 100%)' }}>
          <h3 style={{ margin: '0 0 1rem 0', fontSize: '1.1rem', color: '#a855f7', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Share2 size={20} /> Your Personal Invite Link
          </h3>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '1.5rem', lineHeight: 1.5 }}>
            Share this link with other developers. They will receive <strong>50,000 bonus credits</strong> instantly upon signing up, and you will receive <strong>100,000 credits</strong> when they create their account!
          </p>
          
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <input 
              type="text" 
              readOnly 
              value={referralUrl}
              style={{
                flex: 1, padding: '0.75rem 1rem', background: 'rgba(0,0,0,0.2)', border: '1px solid var(--border-glass)',
                borderRadius: '8px', color: 'var(--text-primary)', fontSize: '0.9rem', outline: 'none'
              }}
            />
            <button 
              onClick={handleCopy}
              className="btn-primary"
              style={{ padding: '0 1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem', background: copied ? '#10b981' : undefined }}
            >
              {copied ? <><Check size={18} /> Copied</> : <><Copy size={18} /> Copy</>}
            </button>
          </div>
        </div>

        {/* Stats */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          <div className="glass-card" style={{ padding: '1.5rem', flex: 1, display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
            <div style={{ background: 'rgba(59, 130, 246, 0.1)', padding: '1rem', borderRadius: '50%' }}>
              <Users size={32} style={{ color: 'var(--accent-primary)' }} />
            </div>
            <div>
              <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Total Friends Invited</div>
              <div style={{ fontSize: '2rem', fontWeight: 800 }}>{data?.total_referred || 0}</div>
            </div>
          </div>
          
          <div className="glass-card" style={{ padding: '1.5rem', flex: 1, display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
            <div style={{ background: 'rgba(16, 185, 129, 0.1)', padding: '1rem', borderRadius: '50%' }}>
              <IndianRupee size={32} style={{ color: '#10b981' }} />
            </div>
            <div>
              <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Credits Earned</div>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: '#10b981' }}>{(data?.total_earned || 0).toLocaleString()}</div>
            </div>
          </div>
        </div>
      </div>
      
    </div>
  );
}
