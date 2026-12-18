import { useState, useEffect } from 'react';
import { api } from '../api/client';
import type { Plan } from '../api/client';
import { useAuth } from '../contexts/auth';
import { CreditCard, Check, Zap, Star, Building2, RefreshCw, AlertCircle } from 'lucide-react';

declare global {
  interface Window {
    Razorpay: any;
  }
}

function PlanCard({ plan, current, disabled, onSelect }: { plan: Plan; current: boolean; disabled?: boolean; onSelect: () => void }) {
  const isEnterprise = plan.subscription_type === 'enterprise';
  const isBusiness = plan.subscription_type === 'business';

  return (
    <div
      className="glass-card"
      style={{
        padding: '1.5rem',
        border: current ? '1.5px solid var(--accent-primary)' : '1px solid var(--border-glass)',
        position: 'relative',
        display: 'flex', flexDirection: 'column',
        transition: 'border-color 0.2s',
      }}
    >
      {current && (
        <div style={{ position: 'absolute', top: '-12px', left: '50%', transform: 'translateX(-50%)', background: 'var(--accent-primary)', color: '#fff', fontSize: '0.7rem', fontWeight: 700, padding: '0.2rem 0.75rem', borderRadius: '99px', whiteSpace: 'nowrap' }}>
          CURRENT PLAN
        </div>
      )}
      {plan.billing_cycle === 'annual' && plan.annual_discount_pct > 0 && (
        <div style={{ position: 'absolute', top: '1rem', right: '1rem', background: '#22c55e', color: '#fff', fontSize: '0.7rem', fontWeight: 700, padding: '0.2rem 0.6rem', borderRadius: '99px' }}>
          -{plan.annual_discount_pct}%
        </div>
      )}

      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
        {isBusiness || isEnterprise ? <Building2 size={18} style={{ color: 'var(--accent-primary)' }} /> : <Star size={18} style={{ color: 'var(--accent-primary)' }} />}
        <span style={{ fontWeight: 700, fontSize: '1rem' }}>{plan.name}</span>
      </div>

      <div style={{ marginBottom: '1rem' }}>
        <span style={{ fontSize: '2rem', fontWeight: 800 }}>₹{plan.price_inr.toLocaleString()}</span>
        <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>/{plan.billing_cycle === 'annual' ? 'year' : 'mo'}</span>
        {plan.billing_cycle === 'annual' && plan.annual_equivalent_inr && (
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
            ≈ ₹{Math.round(plan.price_inr / 12).toLocaleString()}/mo
          </div>
        )}
      </div>

      <div style={{ marginBottom: '1rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
        <Zap size={13} style={{ color: '#f59e0b', marginRight: '0.4rem', verticalAlign: 'middle' }} />
        {plan.monthly_credits.toLocaleString()} credits/month
      </div>

      <ul style={{ margin: '0 0 1.25rem', padding: 0, listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.4rem', flex: 1 }}>
        {(plan.features ?? []).map((f, i) => (
          <li key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: '0.5rem', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
            <Check size={13} style={{ color: '#22c55e', marginTop: '0.15rem', flexShrink: 0 }} />
            {f}
          </li>
        ))}
      </ul>

      <button
        onClick={onSelect}
        disabled={current || isEnterprise || disabled}
        className={current ? '' : 'btn-primary'}
        style={current ? {
          background: 'rgba(59,130,246,0.1)', border: '1px solid var(--accent-primary)', color: 'var(--accent-primary)',
          borderRadius: '8px', padding: '0.65rem', fontWeight: 600, cursor: 'default', width: '100%'
        } : { width: '100%' }}
      >
        {isEnterprise ? 'Contact Sales' : current ? 'Active' : 'Choose Plan'}
      </button>
    </div>
  );
}

export default function Billing() {
  const { user, refreshUser } = useAuth();
  const [plans, setPlans] = useState<Plan[]>([]);
  const [billingCycle, setBillingCycle] = useState<'monthly' | 'annual'>('monthly');
  const [loading, setLoading] = useState(true);
  const [subLoading, setSubLoading] = useState(false);
  const [cancelLoading, setCancelLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api.v1.plans.list({ billing_cycle: billingCycle })
      .then(res => { if (active) setPlans(res.plans ?? []); })
      .catch((error: unknown) => {
        if (active) setError(error instanceof Error ? error.message : 'Unable to load plans');
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [billingCycle]);

  const handleSelect = async (plan: Plan) => {
    if (plan.price_inr === 0) {
      // Free plan — no payment
      setSubLoading(true); setError(null); setSuccess(null);
      try {
        await api.v1.subscribe.create({ plan_slug: plan.slug, billing_cycle: plan.billing_cycle });
        setSuccess(`Switched to ${plan.name}`);
        await refreshUser();
      } catch (e: any) { setError(e.message); }
      finally { setSubLoading(false); }
      return;
    }

    if (!window.Razorpay) { setError('Razorpay SDK not loaded.'); return; }
    setSubLoading(true); setError(null); setSuccess(null);
    try {
      const order = await api.billing.createRazorpayOrder('wallet', plan.id);
      const rzp = new (window as any).Razorpay({
        key: import.meta.env.VITE_RAZORPAY_KEY,
        amount: order.amount,
        currency: 'INR',
        name: 'IndicSetu',
        description: plan.name,
        order_id: order.order_id,
        handler: async (response: any) => {
          try {
            await api.v1.subscribe.create({
              plan_slug: plan.slug,
              billing_cycle: plan.billing_cycle,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_order_id: response.razorpay_order_id,
              razorpay_signature: response.razorpay_signature,
            });
            setSuccess(`✅ Subscribed to ${plan.name}! Credits have been added.`);
            await refreshUser();
          } catch (e: any) { setError(e.message); }
        },
        prefill: { email: user?.email },
        theme: { color: '#3b82f6' },
      });
      rzp.on('payment.failed', () => setSubLoading(false));
      rzp.open();
    } catch (e: any) { 
        setError(e.message); 
        setSubLoading(false);
    }
  };

  const handleCancel = async () => {
    if (!window.confirm('Cancel your subscription? It will be marked cancelled immediately. Your remaining wallet credits stay available.')) return;
    setCancelLoading(true); setError(null);
    try {
      await api.v1.subscribe.cancel();
      setSuccess('Subscription cancelled. Your remaining wallet credits are still available.');
      await refreshUser();
    } catch (e: any) { setError(e.message); }
    finally { setCancelLoading(false); }
  };

  const personalPlans = plans.filter(p => p.subscription_type === 'personal');
  const businessPlans = plans.filter(p => p.subscription_type === 'business' || p.subscription_type === 'enterprise');

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <CreditCard size={24} style={{ color: 'var(--accent-primary)' }} />
          <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Billing</h1>
        </div>
        <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Manage your subscription plan
        </p>
      </div>

      {/* Current subscription status */}
      {user?.plan_slug && (
        <div className="glass-card" style={{ padding: '1rem 1.5rem', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <div style={{ fontWeight: 600 }}>{user.plan_slug} · {user.billing_cycle}</div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
              Status: <strong style={{ color: user.subscription_status === 'active' ? '#22c55e' : '#f59e0b' }}>{user.subscription_status}</strong>
              {user.subscription_expires_at && (
                <span style={{ marginLeft: '0.75rem' }}>· Expires {new Date(user.subscription_expires_at * 1000).toLocaleDateString('en-IN')}</span>
              )}
            </div>
          </div>
          <button
            onClick={handleCancel}
            disabled={cancelLoading}
            style={{ background: 'none', border: '1px solid #ef4444', borderRadius: '8px', color: '#ef4444', padding: '0.45rem 1rem', cursor: 'pointer', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}
          >
            {cancelLoading ? <RefreshCw size={14} className="spin" /> : <AlertCircle size={14} />} Cancel Subscription
          </button>
        </div>
      )}

      {/* Billing cycle toggle */}
      <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '2rem' }}>
        <div style={{ display: 'flex', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '10px', padding: '4px', gap: '4px' }}>
          {(['monthly', 'annual'] as const).map(cycle => (
            <button
              key={cycle}
              onClick={() => setBillingCycle(cycle)}
              style={{
                padding: '0.5rem 1.5rem', borderRadius: '7px', border: 'none', cursor: 'pointer', fontSize: '0.875rem', fontWeight: 600,
                background: billingCycle === cycle ? 'var(--accent-primary)' : 'transparent',
                color: billingCycle === cycle ? '#fff' : 'var(--text-secondary)',
                transition: 'all 0.2s',
              }}
            >
              {cycle === 'monthly' ? 'Monthly' : 'Annual'}
              {cycle === 'annual' && <span style={{ marginLeft: '0.4rem', fontSize: '0.7rem', opacity: 0.9 }}>Save up to 20%</span>}
            </button>
          ))}
        </div>
      </div>

      {/* Messages */}
      {error && <div style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: '10px', padding: '0.9rem 1.25rem', color: '#f87171', marginBottom: '1rem' }}>{error}</div>}
      {success && <div style={{ background: 'rgba(34,197,94,0.1)', border: '1px solid rgba(34,197,94,0.3)', borderRadius: '10px', padding: '0.9rem 1.25rem', color: '#4ade80', marginBottom: '1rem' }}>{success}</div>}

      {loading ? (
        <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-secondary)' }}>Loading plans…</div>
      ) : (
        <>
          {/* Personal plans */}
          <h2 style={{ margin: '0 0 1rem', fontSize: '1rem', fontWeight: 600, color: 'var(--text-secondary)' }}>Personal</h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
            {personalPlans.map(p => (
              <PlanCard
                key={p.id}
                plan={p}
                current={user?.plan_slug === p.slug}
                onSelect={() => handleSelect(p)}
                disabled={subLoading}
              />
            ))}
          </div>

          {/* Business plans */}
          <h2 style={{ margin: '0 0 1rem', fontSize: '1rem', fontWeight: 600, color: 'var(--text-secondary)' }}>Business</h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
            {businessPlans.map(p => (
              <PlanCard
                key={p.id}
                plan={p}
                current={user?.plan_slug === p.slug}
                onSelect={() => handleSelect(p)}
                disabled={subLoading}
              />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
