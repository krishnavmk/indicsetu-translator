import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts';
import { Activity, Type, Hash } from 'lucide-react';

const COLORS = ['#10b981', '#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#14b8a6'];

export default function AdminAnalytics() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const result = await api.admin.analytics();
        setData(result);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return <div className="container fade-in" style={{ textAlign: 'center', marginTop: '5rem' }}>Loading analytics...</div>;
  }

  if (!data) {
    return <div className="container fade-in" style={{ textAlign: 'center', marginTop: '5rem' }}>Failed to load analytics or you do not have permission.</div>;
  }

  return (
    <div className="container fade-in">
      <h1 className="text-gradient" style={{ fontSize: '2.5rem', marginBottom: '2rem' }}>System Analytics</h1>
      
      <div className="grid-2" style={{ marginBottom: '2rem' }}>
        <div className="glass-panel stat-card">
          <Activity size={24} color="var(--accent-primary)" />
          <div style={{ color: 'var(--text-secondary)', marginTop: '1rem', fontSize: '1.1rem' }}>Total Translations</div>
          <div className="stat-value">{data.total_translations?.toLocaleString() || 0}</div>
        </div>
        <div className="glass-panel stat-card">
          <Type size={24} color="var(--accent-secondary)" />
          <div style={{ color: 'var(--text-secondary)', marginTop: '1rem', fontSize: '1.1rem' }}>Total Characters</div>
          <div className="stat-value">{data.total_characters?.toLocaleString() || 0}</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="glass-panel">
          <h3 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Hash size={20} color="var(--accent-primary)" /> Top Topics
          </h3>
          <div style={{ height: '300px' }}>
            {data.topics && data.topics.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.topics}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                    stroke="none"
                  >
                    {data.topics.map((_: any, index: number) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip 
                    contentStyle={{ backgroundColor: 'rgba(15, 23, 42, 0.9)', border: '1px solid var(--border-glass)', borderRadius: '8px' }} 
                    itemStyle={{ color: 'white' }}
                  />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>No topic data available</div>
            )}
          </div>
        </div>

        <div className="glass-panel">
          <h3 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Hash size={20} color="var(--accent-secondary)" /> Top Entities Detected
          </h3>
          <div style={{ height: '300px' }}>
            {data.entities && data.entities.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.entities}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-glass)" vertical={false} />
                  <XAxis dataKey="name" stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)' }} />
                  <YAxis stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)' }} />
                  <Tooltip 
                    cursor={{ fill: 'rgba(255, 255, 255, 0.05)' }}
                    contentStyle={{ backgroundColor: 'rgba(15, 23, 42, 0.9)', border: '1px solid var(--border-glass)', borderRadius: '8px' }}
                  />
                  <Bar dataKey="value" fill="var(--accent-secondary)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>No entity data available</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
