import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { CreditCard, Pencil, Check, X } from 'lucide-react';

export default function AdminPlans() {
  const [plans, setPlans] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<number | null>(null);
  const [editVals, setEditVals] = useState<Record<string, any>>({});
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    try { const r = await api.v1.admin.plans.list(); setPlans(r.plans ?? []); } finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const startEdit = (p: any) => {
    setEditing(p.id);
    setEditVals({ name: p.name, price_inr: p.price_inr, monthly_credits: p.monthly_credits, annual_discount_pct: p.annual_discount_pct, is_active: p.is_active });
  };

  const save = async (id: number) => {
    setSaving(true);
    try {
      await api.v1.admin.plans.update(id, editVals);
      setEditing(null);
      load();
    } catch (e: any) { alert(e.message); } finally { setSaving(false); }
  };

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <CreditCard size={24} style={{ color: 'var(--accent-primary)' }} />
        <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Plans</h1>
      </div>

      <div className="glass-card" style={{ padding: '0', overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.875rem' }}>
          <thead>
            <tr style={{ background: 'rgba(255,255,255,0.04)', color: 'var(--text-secondary)' }}>
              {['Plan', 'Type', 'Cycle', 'Price ₹', 'Credits/mo', 'Discount%', 'Active', 'Actions'].map(h => (
                <th key={h} style={{ padding: '0.65rem 0.9rem', textAlign: 'left', fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? <tr><td colSpan={8} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>Loading…</td></tr>
              : plans.map(p => {
                const isEditing = editing === p.id;
                return (
                  <tr key={p.id} style={{ borderTop: '1px solid var(--border-glass)' }}>
                    <td style={{ padding: '0.75rem 0.9rem', fontWeight: 600 }}>
                      {isEditing ? <input value={editVals.name} onChange={e => setEditVals(v => ({ ...v, name: e.target.value }))} style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '6px', color: 'var(--text-primary)', padding: '0.3rem 0.5rem', width: '120px', fontSize: '0.85rem' }} /> : p.name}
                    </td>
                    <td style={{ padding: '0.75rem 0.9rem', color: 'var(--text-secondary)' }}>{p.subscription_type}</td>
                    <td style={{ padding: '0.75rem 0.9rem', color: 'var(--text-secondary)' }}>{p.billing_cycle}</td>
                    <td style={{ padding: '0.75rem 0.9rem' }}>
                      {isEditing ? <input type="number" value={editVals.price_inr} onChange={e => setEditVals(v => ({ ...v, price_inr: Number(e.target.value) }))} style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '6px', color: 'var(--text-primary)', padding: '0.3rem 0.5rem', width: '80px', fontSize: '0.85rem' }} /> : `₹${p.price_inr.toLocaleString()}`}
                    </td>
                    <td style={{ padding: '0.75rem 0.9rem' }}>
                      {isEditing ? <input type="number" value={editVals.monthly_credits} onChange={e => setEditVals(v => ({ ...v, monthly_credits: Number(e.target.value) }))} style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '6px', color: 'var(--text-primary)', padding: '0.3rem 0.5rem', width: '90px', fontSize: '0.85rem' }} /> : p.monthly_credits.toLocaleString()}
                    </td>
                    <td style={{ padding: '0.75rem 0.9rem' }}>
                      {isEditing ? <input type="number" value={editVals.annual_discount_pct} onChange={e => setEditVals(v => ({ ...v, annual_discount_pct: Number(e.target.value) }))} style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', borderRadius: '6px', color: 'var(--text-primary)', padding: '0.3rem 0.5rem', width: '60px', fontSize: '0.85rem' }} /> : `${p.annual_discount_pct}%`}
                    </td>
                    <td style={{ padding: '0.75rem 0.9rem' }}>
                      {isEditing
                        ? <input type="checkbox" checked={editVals.is_active} onChange={e => setEditVals(v => ({ ...v, is_active: e.target.checked }))} />
                        : <span style={{ color: p.is_active ? '#22c55e' : '#f87171' }}>{p.is_active ? 'Yes' : 'No'}</span>}
                    </td>
                    <td style={{ padding: '0.75rem 0.9rem' }}>
                      {isEditing ? (
                        <div style={{ display: 'flex', gap: '0.4rem' }}>
                          <button onClick={() => save(p.id)} disabled={saving} style={{ background: 'rgba(34,197,94,0.15)', border: 'none', borderRadius: '6px', color: '#4ade80', padding: '0.3rem 0.6rem', cursor: 'pointer' }}><Check size={13} /></button>
                          <button onClick={() => setEditing(null)} style={{ background: 'rgba(239,68,68,0.1)', border: 'none', borderRadius: '6px', color: '#f87171', padding: '0.3rem 0.6rem', cursor: 'pointer' }}><X size={13} /></button>
                        </div>
                      ) : (
                        <button onClick={() => startEdit(p)} style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '0.25rem' }}>
                          <Pencil size={14} />
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
