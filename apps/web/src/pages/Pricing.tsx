import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Check, Star, Building2, Zap } from 'lucide-react';

interface Plan {
  id: number;
  slug: string;
  name: string;
  subscription_type: string;
  billing_cycle: string;
  price_inr: number;
  annual_equivalent_inr?: number;
  annual_discount_pct: number;
  monthly_credits: number;
  features: string[];
}

export default function Pricing() {
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loading, setLoading] = useState(true);
  const [billingCycle, setBillingCycle] = useState<'monthly' | 'annual'>('monthly');

  useEffect(() => {
    fetch(`${import.meta.env.VITE_API_BASE || ''}/v1/plans?billing_cycle=${billingCycle}`)
      .then(res => res.json())
      .then(data => {
        setPlans(data.plans || []);
        setLoading(false);
      })
      .catch(e => {
        console.error(e);
        setLoading(false);
      });
  }, [billingCycle]);

  const personalPlans = plans.filter(p => p.subscription_type === 'personal');
  const businessPlans = plans.filter(p => p.subscription_type === 'business' || p.subscription_type === 'enterprise');

  return (
    <div style={{ paddingBottom: '6rem' }}>
      {/* Header */}
      <section style={{ textAlign: 'center', padding: '4rem 2rem' }}>
        <h1 style={{ fontSize: '3rem', fontWeight: 800, color: '#fff', marginBottom: '1rem', letterSpacing: '-0.5px' }}>Simple, transparent pricing</h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.2rem', maxWidth: '600px', margin: '0 auto 2rem' }}>
          Pay only for what you use, or upgrade to a subscription for massive character quotas and priority support.
        </p>

        {/* Toggle */}
        <div style={{ display: 'inline-flex', background: 'rgba(0,0,0,0.3)', padding: '0.4rem', borderRadius: '12px', border: '1px solid var(--border-glass)' }}>
          {(['monthly', 'annual'] as const).map(cycle => (
            <button
              key={cycle}
              onClick={() => setBillingCycle(cycle)}
              style={{
                padding: '0.6rem 2rem', borderRadius: '8px', border: 'none', cursor: 'pointer', fontSize: '0.95rem', fontWeight: 600,
                background: billingCycle === cycle ? 'var(--accent-primary)' : 'transparent',
                color: billingCycle === cycle ? '#fff' : 'var(--text-secondary)',
                transition: 'all 0.2s',
              }}
            >
              {cycle === 'monthly' ? 'Monthly' : 'Annual'}
              {cycle === 'annual' && <span style={{ marginLeft: '0.5rem', fontSize: '0.75rem', opacity: 0.9 }}>Save 20%</span>}
            </button>
          ))}
        </div>
      </section>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-secondary)' }}>Loading plans...</div>
      ) : (
        <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '0 2rem' }}>
          
          <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: '#fff', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Star size={20} color="var(--accent-primary)" /> Personal Plans
          </h2>
          <div className="public-pricing-grid" style={{ marginBottom: '4rem' }}>
            {personalPlans.map(plan => (
              <PricingCard key={plan.id} plan={plan} />
            ))}
          </div>

          <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: '#fff', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Building2 size={20} color="#10b981" /> Business Plans
          </h2>
          <div className="public-pricing-grid">
            {businessPlans.map(plan => (
              <PricingCard key={plan.id} plan={plan} isBusiness={true} />
            ))}
          </div>

        </div>
      )}
    </div>
  );
}

function PricingCard({ plan, isBusiness = false }: { plan: Plan; isBusiness?: boolean }) {
  const isEnterprise = plan.subscription_type === 'enterprise';
  
  return (
    <div className="glass-card" style={{ 
      padding: '2rem', 
      display: 'flex', flexDirection: 'column',
      border: isBusiness && !isEnterprise ? '1px solid rgba(16,185,129,0.3)' : '1px solid var(--border-glass)',
      position: 'relative'
    }}>
      {plan.billing_cycle === 'annual' && plan.annual_discount_pct > 0 && (
        <div style={{ position: 'absolute', top: '-10px', right: '1rem', background: '#22c55e', color: '#fff', fontSize: '0.75rem', fontWeight: 700, padding: '0.2rem 0.8rem', borderRadius: '99px' }}>
          Save {plan.annual_discount_pct}%
        </div>
      )}

      <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#fff', marginBottom: '1rem' }}>{plan.name}</h3>
      
      <div style={{ marginBottom: '1.5rem' }}>
        <span style={{ fontSize: '2.5rem', fontWeight: 800, color: '#fff' }}>₹{plan.price_inr.toLocaleString()}</span>
        <span style={{ color: 'var(--text-secondary)' }}>/{plan.billing_cycle === 'annual' ? 'year' : 'mo'}</span>
        {plan.billing_cycle === 'annual' && plan.annual_equivalent_inr && (
          <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
            Equivalent to ₹{Math.round(plan.price_inr / 12).toLocaleString()}/mo
          </div>
        )}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', padding: '0.75rem', background: 'rgba(255,255,255,0.05)', borderRadius: '8px', marginBottom: '1.5rem', color: '#fff', fontWeight: 600 }}>
        <Zap size={16} color="#f59e0b" />
        {plan.monthly_credits.toLocaleString()} credits / mo
      </div>

      <ul style={{ listStyle: 'none', padding: 0, margin: '0 0 2rem 0', display: 'flex', flexDirection: 'column', gap: '0.75rem', flex: 1 }}>
        {plan.features.map((f, i) => (
          <li key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: '0.75rem', color: 'var(--text-secondary)', fontSize: '0.95rem', lineHeight: 1.4 }}>
            <Check size={16} color={isBusiness ? "#10b981" : "var(--accent-primary)"} style={{ marginTop: '0.1rem', flexShrink: 0 }} />
            {f}
          </li>
        ))}
      </ul>

      <Link 
        to="/register" 
        className="btn-primary" 
        style={{ 
          textAlign: 'center', 
          textDecoration: 'none', 
          padding: '1rem', 
          fontWeight: 600,
          background: isEnterprise ? 'transparent' : isBusiness ? '#10b981' : 'var(--accent-primary)',
          border: isEnterprise ? '1px solid var(--border-glass)' : 'none',
          color: '#fff'
        }}
      >
        {isEnterprise ? 'Contact Sales' : 'Get Started'}
      </Link>
    </div>
  );
}
