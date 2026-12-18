import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { Calculator, TrendingUp, IndianRupee, Zap, AlertCircle } from 'lucide-react';
import { useAuth } from '../contexts/auth';
import { Navigate } from 'react-router-dom';

export default function AdminEconomics() {
  const { user } = useAuth();
  const [mrr, setMrr] = useState(0);
  const [loading, setLoading] = useState(true);

  // Assumptions
  const [gpuCostPerHourUSD, setGpuCostPerHourUSD] = useState(2.0); // e.g. A10G/L40S
  const [usdToInr, setUsdToInr] = useState(83);
  const [tokensPerSecond, setTokensPerSecond] = useState(500); // 1B model throughput
  const [avgTokensPerRequest] = useState(100);
  
  useEffect(() => {
    api.v1.admin.overview()
      .then(res => setMrr(res.mrr_inr || 0))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (user?.role !== 'admin') return <Navigate to="/dashboard" replace />;
  if (loading) return <div style={{ padding: '3rem', textAlign: 'center' }}>Loading...</div>;

  // Derived metrics
  const gpuCostPerHourINR = gpuCostPerHourUSD * usdToInr;
  const gpuCostPerMonthINR = gpuCostPerHourINR * 24 * 30; // 1 Server, 24/7
  const tokensPerHour = tokensPerSecond * 3600;
  const theoreticalRequestsPerHour = tokensPerHour / avgTokensPerRequest;
  const theoreticalRequestsPerMonth = theoreticalRequestsPerHour * 24 * 30;

  // Assuming avg yield per request is ₹0.05 (based on 10M credits for ₹20k business plan, etc)
  const yieldPerRequestINR = 0.05; 
  const maxRevenuePerServerMonth = theoreticalRequestsPerMonth * yieldPerRequestINR;

  const currentProfit = mrr - gpuCostPerMonthINR;
  const isProfitable = currentProfit > 0;
  const gapTo1L = Math.max(0, 100000 - mrr);

  // Scenarios
  const scenarios = [
    { target: 10000, label: '₹10K MRR' },
    { target: 100000, label: '₹1L MRR' },
    { target: 500000, label: '₹5L MRR' },
    { target: 1000000, label: '₹10L MRR' },
  ];

  return (
    <div style={{ paddingBottom: '4rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2rem' }}>
        <Calculator size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Unit Economics & Forecasting</h1>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
        
        {/* Current State */}
        <div className="glass-card" style={{ padding: '1.5rem' }}>
          <h3 style={{ margin: '0 0 1rem 0', fontSize: '1rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <IndianRupee size={16} /> Current Run-Rate
          </h3>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span>Current MRR:</span>
            <span style={{ fontWeight: 600 }}>₹{mrr.toLocaleString()}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span>GPU Fixed Cost (1x):</span>
            <span style={{ fontWeight: 600, color: '#ef4444' }}>-₹{Math.round(gpuCostPerMonthINR).toLocaleString()}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', paddingTop: '0.5rem', borderTop: '1px solid var(--border-glass)' }}>
            <span>Net Profit / mo:</span>
            <span style={{ fontWeight: 800, color: isProfitable ? '#10b981' : '#ef4444' }}>
              {isProfitable ? '+' : ''}₹{Math.round(currentProfit).toLocaleString()}
            </span>
          </div>
        </div>

        {/* Path to 1L */}
        <div className="glass-card" style={{ padding: '1.5rem', border: '1px solid rgba(168, 85, 247, 0.3)', background: 'linear-gradient(145deg, rgba(168, 85, 247, 0.05) 0%, rgba(0,0,0,0) 100%)' }}>
          <h3 style={{ margin: '0 0 1rem 0', fontSize: '1rem', color: '#a855f7', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <TrendingUp size={16} /> Path to ₹1L MRR
          </h3>
          <div style={{ marginBottom: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: '0.4rem' }}>
              <span>Progress</span>
              <span>{Math.min(100, Math.round((mrr / 100000) * 100))}%</span>
            </div>
            <div style={{ width: '100%', height: '8px', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', overflow: 'hidden' }}>
              <div style={{ height: '100%', width: `${Math.min(100, (mrr / 100000) * 100)}%`, background: '#a855f7' }}></div>
            </div>
          </div>
          {gapTo1L > 0 ? (
            <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
              Gap: <strong style={{ color: '#fff' }}>₹{gapTo1L.toLocaleString()}</strong>
              <br />Needed: ~{Math.ceil(gapTo1L / 20000)} more Business Plans (₹20k/mo)
            </div>
          ) : (
            <div style={{ fontSize: '0.9rem', color: '#10b981', fontWeight: 600 }}>
              🎉 Milestone Achieved!
            </div>
          )}
        </div>

      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '1.5rem', alignItems: 'start' }}>
        
        {/* Hardware assumptions */}
        <div className="glass-card" style={{ padding: '1.5rem' }}>
          <h3 style={{ margin: '0 0 1rem 0', fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Zap size={16} color="var(--accent-primary)" /> Hardware Assumptions
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>GPU Cost ($/hr)</label>
              <input type="number" step="0.1" className="input-field" value={gpuCostPerHourUSD} onChange={e => setGpuCostPerHourUSD(Number(e.target.value))} style={{ marginBottom: 0 }} />
            </div>
            <div>
              <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>USD to INR</label>
              <input type="number" className="input-field" value={usdToInr} onChange={e => setUsdToInr(Number(e.target.value))} style={{ marginBottom: 0 }} />
            </div>
            <div>
              <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Tokens / sec throughput</label>
              <input type="number" className="input-field" value={tokensPerSecond} onChange={e => setTokensPerSecond(Number(e.target.value))} style={{ marginBottom: 0 }} />
            </div>
          </div>
          
          <div style={{ marginTop: '1.5rem', paddingTop: '1rem', borderTop: '1px solid var(--border-glass)', fontSize: '0.85rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.4rem' }}>
              <span>Monthly Server Cost:</span>
              <strong>₹{Math.round(gpuCostPerMonthINR).toLocaleString()}</strong>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Max Revenue Capacity / Server:</span>
              <strong style={{ color: '#10b981' }}>~₹{Math.round(maxRevenuePerServerMonth).toLocaleString()}</strong>
            </div>
            <div style={{ marginTop: '1rem', color: 'var(--text-secondary)', fontSize: '0.75rem', lineHeight: 1.4 }}>
              *Assuming 100% utilisation. Real-world max revenue per server is likely 20-30% of theoretical maximum due to traffic spikes.
            </div>
          </div>
        </div>

        {/* Revenue Scenarios */}
        <div className="glass-card" style={{ padding: '1.5rem' }}>
          <h3 style={{ margin: '0 0 1.5rem 0', fontSize: '1rem' }}>Growth Scenarios</h3>
          <div className="table-responsive">
            <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              <thead>
                <tr>
                  <th style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)' }}>Target MRR</th>
                  <th style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)' }}>Est. Servers Needed*</th>
                  <th style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)' }}>Infra Cost (INR)</th>
                  <th style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)' }}>Est. Profit (INR)</th>
                  <th style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-glass)', color: 'var(--text-secondary)' }}>Margin</th>
                </tr>
              </thead>
              <tbody>
                {scenarios.map(sc => {
                  // Assuming real-world safe capacity is 25% of theoretical max revenue
                  const safeCapacityPerServer = maxRevenuePerServerMonth * 0.25;
                  const serversNeeded = Math.max(1, Math.ceil(sc.target / safeCapacityPerServer));
                  const infraCost = serversNeeded * gpuCostPerMonthINR;
                  const profit = sc.target - infraCost;
                  const margin = profit > 0 ? ((profit / sc.target) * 100).toFixed(1) : '< 0';

                  return (
                    <tr key={sc.target} style={{ borderBottom: '1px solid var(--border-glass)' }}>
                      <td style={{ padding: '1rem', fontWeight: 600 }}>{sc.label}</td>
                      <td style={{ padding: '1rem' }}>{serversNeeded}</td>
                      <td style={{ padding: '1rem', color: '#ef4444' }}>-₹{Math.round(infraCost).toLocaleString()}</td>
                      <td style={{ padding: '1rem', fontWeight: 600, color: profit > 0 ? '#10b981' : '#ef4444' }}>
                        ₹{Math.round(profit).toLocaleString()}
                      </td>
                      <td style={{ padding: '1rem' }}>{margin}%</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '1.5rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
            <AlertCircle size={14} /> 
            <span>*Servers needed is calculated assuming 25% average utilisation factor for peak-hour safety.</span>
          </div>
        </div>

      </div>
    </div>
  );
}
