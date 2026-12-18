import { useEffect, useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { api } from '../api/client';
import { KeyRound, Mail, ArrowRight, Eye, EyeOff, Hash } from 'lucide-react';

export default function Register() {
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [referralCode, setReferralCode] = useState(searchParams.get('ref') || '');
  const [notice, setNotice] = useState<{version: string; adult_only: boolean} | null>(null);
  const [adultConfirmed, setAdultConfirmed] = useState(false);
  useEffect(() => { api.v1.privacy.notice().then(setNotice).catch(() => setError('Unable to load the privacy notice. Please retry.')); }, []);
  const [privacyAcknowledged, setPrivacyAcknowledged] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    
    try {
      await api.auth.register({ 
        email, 
        password,
        privacy_acknowledged: privacyAcknowledged,
        notice_version: notice?.version || "",
        adult_confirmed: adultConfirmed,
        referral_code: referralCode.trim() || undefined 
      });
      // Redirect to login on success
      navigate('/login');
    } catch (err: any) {
      setError(err.message || 'Failed to register');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="container" style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '80vh' }}>
      <div className="glass-panel fade-in" style={{ width: '100%', maxWidth: '450px' }}>
        <h2 className="text-gradient" style={{ textAlign: 'center', fontSize: '2rem', marginBottom: '0.5rem' }}>IndicSetu</h2>
        <p style={{ textAlign: 'center', color: 'var(--text-secondary)', marginBottom: '1rem' }}>Create your developer account</p>
        
        <div style={{ background: 'rgba(59, 130, 246, 0.1)', border: '1px solid rgba(59, 130, 246, 0.2)', padding: '0.75rem', borderRadius: '8px', marginBottom: '2rem', textAlign: 'center', color: 'var(--accent-secondary)' }}>
          <span style={{ fontSize: '1.2rem', marginRight: '0.5rem' }}>🎁</span>
          <strong>Sign up today and get 1,000 free API credits!</strong>
        </div>
        
        {error && <div style={{ color: '#ef4444', marginBottom: '1rem', textAlign: 'center', background: 'rgba(239, 68, 68, 0.1)', padding: '0.75rem', borderRadius: '8px' }}>{error}</div>}
        
        <form onSubmit={handleSubmit}>
          <div className="input-group">
            <label>Email Address</label>
            <div style={{ position: 'relative' }}>
              <Mail style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} size={18} />
              <input 
                type="email" 
                className="input-field" 
                style={{ paddingLeft: '2.5rem' }}
                value={email} 
                onChange={(e) => setEmail(e.target.value)} 
                required 
              />
            </div>
          </div>
          
          <div className="input-group">
            <label>Password</label>
            <div style={{ position: 'relative' }}>
              <KeyRound style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} size={18} />
              <input 
                type={showPassword ? "text" : "password"} 
                className="input-field" 
                style={{ paddingLeft: '2.5rem', paddingRight: '2.5rem' }}
                value={password} 
                onChange={(e) => setPassword(e.target.value)} 
                required 
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                style={{
                  position: 'absolute',
                  right: '12px',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  color: 'var(--text-secondary)',
                  padding: 0,
                  display: 'flex'
                }}
                title={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>
          
          <div className="input-group">
            <label>Referral Code (Optional)</label>
            <div style={{ position: 'relative' }}>
              <Hash style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} size={18} />
              <input 
                type="text" 
                className="input-field" 
                style={{ paddingLeft: '2.5rem', textTransform: 'uppercase' }}
                value={referralCode} 
                onChange={(e) => setReferralCode(e.target.value.toUpperCase())} 
                placeholder="e.g. SETU2025"
              />
            </div>
          </div>
          
          <p>We use your email and password hash to manage your account, and usage and billing records to provide the service. Translation content is processed to produce your result. Read the <Link to="/privacy">privacy notice</Link> for details and rights.</p>
          <label style={{ display: 'flex', gap: '0.5rem' }}>
            <input type="checkbox" required checked={privacyAcknowledged} onChange={e => setPrivacyAcknowledged(e.target.checked)} />
            I have read the privacy notice and request account and translation services.
          </label>
          {notice?.adult_only && <label style={{ display: 'block' }}><input type="checkbox" required checked={adultConfirmed} onChange={e => setAdultConfirmed(e.target.checked)} /> I am 18 or older.</label>}
          <button type="submit" className="btn-primary" style={{ width: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '0.5rem', marginTop: '1rem' }} disabled={isLoading || !notice}>
            {isLoading ? 'Creating...' : 'Create Account'}
            {!isLoading && <ArrowRight size={18} />}
          </button>
        </form>
        
        <div style={{ textAlign: 'center', marginTop: '2rem', color: 'var(--text-secondary)' }}>
          Already have an account? <Link to="/login" style={{ color: 'var(--accent-secondary)', fontWeight: '600' }}>Sign In</Link>
        </div>
      </div>
    </div>
  );
}
