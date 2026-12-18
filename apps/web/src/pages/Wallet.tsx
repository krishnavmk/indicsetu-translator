import { useState, useEffect } from 'react';
import { api } from '../api/client';
import type { Wallet, CreditTransaction } from '../api/client';
import { useAuth } from '../contexts/auth';
import { RefreshCw, Plus, PackageOpen, Download, Zap } from 'lucide-react';
import { Link } from 'react-router-dom';

declare global {
  interface Window {
    Razorpay: any;
  }
}

function formatTs(ts: number) {
  return new Date(ts * 1000).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
}

export default function WalletPage() {
  const { user, refreshUser } = useAuth();
  const [wallet, setWallet] = useState<Wallet | null>(null);
  const [txns, setTxns] = useState<CreditTransaction[]>([]);
  const [loading, setLoading] = useState(true);
  
  // Topup State
  const [isTopupOpen, setIsTopupOpen] = useState(false);
  const [topupAmount, setTopupAmount] = useState(500);
  const [topupLoading, setTopupLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.v1.wallet.get();
      setWallet(res.wallet);
      setTxns(res.transactions);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleTopup = async () => {
    if (!window.Razorpay) {
      setError('Razorpay SDK not loaded. Please refresh the page.');
      return;
    }
    setTopupLoading(true);
    setError(null);
    try {
      const order = await api.v1.wallet.topup(topupAmount);
      const rzpKey = import.meta.env.VITE_RAZORPAY_KEY;
      const rzp = new (window as any).Razorpay({
        key: rzpKey,
        amount: order.amount,
        currency: 'INR',
        name: 'IndicSetu',
        description: `Top up ${topupAmount.toLocaleString()} credits`,
        order_id: order.order_id,
        handler: async (res: any) => {
          try {
            await api.v1.wallet.verifyTopup({
              razorpay_payment_id: res.razorpay_payment_id,
              razorpay_order_id: res.razorpay_order_id,
              razorpay_signature: res.razorpay_signature,
            });
            // After payment verified, close topup and reload
            setIsTopupOpen(false);
            await load();
            await refreshUser();
          } catch (e: any) {
            setError(e.message || "Failed to verify topup");
          }
        },
        prefill: { email: user?.email },
        theme: { color: '#3b82f6' },
      });
      rzp.open();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setTopupLoading(false);
    }
  };

  // Filter to ONLY show payments (topups or positive amounts)
  const paymentTxns = txns.filter(t => t.amount > 0 || t.type === 'TOPUP');
  const QUICK_AMOUNTS = [100, 500, 1000, 2000, 5000];

  return (
    <div>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2rem' }}>
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 600 }}>Billing</h1>
        {user?.plan_slug && (
          <span style={{ 
            fontSize: '0.75rem', 
            background: 'rgba(255,255,255,0.08)', 
            padding: '2px 8px', 
            borderRadius: '99px',
            color: 'var(--text-secondary)'
          }}>
            {user.plan_slug.charAt(0).toUpperCase() + user.plan_slug.slice(1)}
          </span>
        )}
      </div>

      {/* Cards Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))', gap: '1.5rem', marginBottom: '1.5rem' }}>
        
        {/* Credits Card */}
        <div className="glass-card" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.5rem' }}>
              <div>
                <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1 }}>
                  {wallet?.balance.toLocaleString(undefined, { minimumFractionDigits: 2 }) ?? '0.00'}
                </div>
                <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginTop: '0.5rem' }}>Credits Left</div>
              </div>
              <button 
                onClick={() => setIsTopupOpen(!isTopupOpen)}
                className="btn-primary" 
                style={{ padding: '0.5rem 1rem', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '0.4rem', background: '#22c55e', color: '#fff' }}
              >
                <Plus size={16} /> Add Credits
              </button>
            </div>
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5, margin: '1.5rem 0 0 0' }}>
            Your available credit balance. Add credits anytime to keep building without interruption.
          </p>
        </div>

        {/* Auto Recharge Card */}
        <div className="glass-card" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <div style={{ fontSize: '1.1rem', fontWeight: 600, color: 'var(--text-primary)' }}>Auto-Recharge</div>
              <button 
                onClick={() => alert("Auto-recharge is coming soon!")}
                className="btn-secondary" 
                style={{ padding: '0.5rem 1rem', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}
              >
                Set Up Auto-Recharge
              </button>
            </div>
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5, margin: '1.5rem 0 0 0' }}>
            Automatically top up credits when your balance runs low. Set a threshold and top-up amount.
          </p>
        </div>
      </div>

      {/* Topup Inline Panel (Expands when Add Credits is clicked) */}
      {isTopupOpen && (
        <div className="glass-card" style={{ padding: '1.5rem', marginBottom: '2rem', border: '1px solid rgba(34, 197, 94, 0.3)', background: 'rgba(34, 197, 94, 0.05)' }}>
          <h3 style={{ margin: '0 0 1rem', fontSize: '1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Zap size={16} color="#22c55e" /> Select Top-up Amount
          </h3>

          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
            {QUICK_AMOUNTS.map(amt => (
              <button
                key={amt}
                onClick={() => setTopupAmount(amt)}
                style={{
                  padding: '0.45rem 1rem', borderRadius: '8px', fontSize: '0.875rem',
                  border: `1px solid ${topupAmount === amt ? '#22c55e' : 'var(--border-glass)'}`,
                  background: topupAmount === amt ? 'rgba(34, 197, 94, 0.15)' : 'rgba(255,255,255,0.05)',
                  color: topupAmount === amt ? '#22c55e' : 'var(--text-primary)',
                  cursor: 'pointer'
                }}
              >
                ₹{amt}
              </button>
            ))}
            <input
              type="number"
              min={10}
              max={500000}
              value={topupAmount}
              onChange={e => setTopupAmount(Number(e.target.value))}
              style={{
                width: '110px', background: 'rgba(255,255,255,0.05)',
                border: `1px solid ${!QUICK_AMOUNTS.includes(topupAmount) ? '#22c55e' : 'var(--border-glass)'}`, 
                borderRadius: '8px',
                color: 'var(--text-primary)', padding: '0.45rem 0.75rem', fontSize: '0.875rem'
              }}
              placeholder="Custom ₹"
            />
          </div>

          <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '1rem' }}>
            ₹1 = ~{Math.round(topupAmount).toLocaleString()} credits. Processed securely via Razorpay.
          </div>

          {error && (
            <div style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: '8px', padding: '0.75rem', color: '#f87171', fontSize: '0.875rem', marginBottom: '1rem' }}>
              {error}
            </div>
          )}

          <div style={{ display: 'flex', gap: '1rem' }}>
            <button
              onClick={handleTopup}
              disabled={topupLoading || topupAmount < 10}
              className="btn-primary"
              style={{ background: '#22c55e', color: '#fff', display: 'flex', alignItems: 'center', gap: '0.5rem' }}
            >
              {topupLoading ? <RefreshCw size={15} className="spin" /> : <Plus size={15} />}
              {topupLoading ? 'Opening Razorpay…' : `Pay ₹${topupAmount}`}
            </button>
            <button 
              onClick={() => setIsTopupOpen(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div style={{ borderBottom: '1px solid var(--border-glass)', marginBottom: '2rem' }}>
        <div style={{ 
          display: 'inline-block', 
          padding: '0.75rem 1rem', 
          borderBottom: '2px solid var(--text-primary)',
          color: 'var(--text-primary)',
          fontWeight: 500,
          fontSize: '0.95rem'
        }}>
          Payment History
        </div>
      </div>

      {/* Payment History Content */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-secondary)' }}>
          <RefreshCw size={24} className="spin" style={{ margin: '0 auto 1rem' }} />
          Loading...
        </div>
      ) : paymentTxns.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '4rem 2rem', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <div style={{ marginBottom: '1.5rem', opacity: 0.8 }}>
            {/* Box Icon Graphic resembling screenshot */}
            <PackageOpen size={80} color="#b45309" strokeWidth={1} style={{ filter: 'drop-shadow(0 10px 8px rgba(0,0,0,0.5))' }} />
          </div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '0.5rem' }}>No Payment History</h2>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', maxWidth: '400px' }}>
            Your payment transactions will appear here once you add credits to your account.
          </p>
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
            <Link to="/dashboard/billing" className="btn-secondary" style={{ padding: '0.6rem 1.25rem', textDecoration: 'none' }}>
              View Pricing
            </Link>
            <button 
              onClick={() => setIsTopupOpen(true)}
              className="btn-primary" 
              style={{ background: '#fff', color: '#000', padding: '0.6rem 1.25rem' }}
            >
              Add Credits
            </button>
          </div>
        </div>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.875rem' }}>
            <thead>
              <tr style={{ color: 'var(--text-secondary)', textAlign: 'left', borderBottom: '1px solid var(--border-glass)' }}>
                <th style={{ padding: '0.75rem 1rem' }}>Transaction ID</th>
                <th style={{ padding: '0.75rem 1rem' }}>Description</th>
                <th style={{ padding: '0.75rem 1rem' }}>Date</th>
                <th style={{ padding: '0.75rem 1rem', textAlign: 'right' }}>Amount</th>
                <th style={{ padding: '0.75rem 1rem', textAlign: 'right' }}>Invoice</th>
              </tr>
            </thead>
            <tbody>
              {paymentTxns.map((t, i) => (
                <tr key={i} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                  <td style={{ padding: '1rem', color: 'var(--text-primary)', fontWeight: 500 }}>
                    {t.ref_id || `txn_${t.created_at.toString().slice(-6)}`}
                  </td>
                  <td style={{ padding: '1rem', color: 'var(--text-secondary)' }}>
                    {t.description || 'Credit Top-up'}
                  </td>
                  <td style={{ padding: '1rem', color: 'var(--text-secondary)' }}>
                    {formatTs(t.created_at)}
                  </td>
                  <td style={{ padding: '1rem', textAlign: 'right', color: '#22c55e', fontWeight: 600 }}>
                    +{t.amount.toLocaleString()} cr
                  </td>
                  <td style={{ padding: '1rem', textAlign: 'right' }}>
                    <button 
                      className="btn-secondary" 
                      style={{ padding: '0.3rem 0.75rem', fontSize: '0.75rem', opacity: 0.5, cursor: 'not-allowed', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}
                      title="Invoice generation coming soon"
                    >
                      <Download size={12} /> PDF (Soon)
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
