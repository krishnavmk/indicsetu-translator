import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { api } from '../api/client';
import { useAuth } from '../contexts/auth';
import {
  Key, Languages, LogOut, Gift,
  Wallet, CreditCard, History,
  Users, BarChart3, BadgeDollarSign, Zap, ChevronDown, ChevronUp, Building2,
  Menu, X, Calculator, MessageSquare, Volume2, Mic, FileText, Video
} from 'lucide-react';
import { useState, useEffect } from 'react';

const NAV_LINK_STYLE = (isActive: boolean): React.CSSProperties => ({
  display: 'flex', alignItems: 'center', gap: '0.75rem', padding: '0.65rem 1rem',
  borderRadius: '8px', color: isActive ? 'var(--accent-primary)' : 'var(--text-primary)',
  background: isActive ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
  textDecoration: 'none', fontWeight: isActive ? '600' : '400',
  fontSize: '0.9rem', transition: 'background 0.15s, color 0.15s',
});

function SidebarSection({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom: '0.25rem' }}>
      <div style={{ fontSize: '0.68rem', textTransform: 'uppercase', color: 'var(--text-secondary)', letterSpacing: '0.07em', marginBottom: '0.35rem', paddingLeft: '1rem' }}>
        {label}
      </div>
      {children}
    </div>
  );
}

function AdminNavGroup() {
  const [open, setOpen] = useState(true);
  return (
    <div style={{ marginTop: '0.5rem' }}>
      <button
        onClick={() => setOpen(v => !v)}
        style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%', padding: '0.5rem 1rem', background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-secondary)', fontSize: '0.68rem', textTransform: 'uppercase', letterSpacing: '0.07em' }}
      >
        Admin {open ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
      </button>
      {open && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.2rem' }}>
          {[
            { to: '/dashboard/admin', label: 'Overview', icon: <BarChart3 size={16} />, end: true },
            { to: '/dashboard/admin/users', label: 'Users', icon: <Users size={16} /> },
            { to: '/dashboard/admin/subscriptions', label: 'Subscriptions', icon: <BadgeDollarSign size={16} /> },
            { to: '/dashboard/admin/transactions', label: 'Transactions', icon: <Wallet size={16} /> },
            { to: '/dashboard/admin/usage', label: 'AI Usage', icon: <Zap size={16} /> },
            { to: '/dashboard/admin/plans', label: 'Plans', icon: <CreditCard size={16} /> },
            { to: '/dashboard/admin/orgs', label: 'Orgs', icon: <Building2 size={16} /> },
            { to: '/dashboard/admin/economics', label: 'Economics', icon: <Calculator size={16} /> },
          ].map(item => (
            <NavLink key={item.to} to={item.to} end={item.end} style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              {item.icon} {item.label}
            </NavLink>
          ))}
        </div>
      )}
    </div>
  );
}

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();
  const [needsNotice, setNeedsNotice] = useState(false);
  useEffect(() => { api.v1.privacy.state().then(state => setNeedsNotice(state.acknowledgment_required)).catch(() => {}); }, [location.pathname]);

  // Close sidebar on navigation on mobile
  useEffect(() => {
    setSidebarOpen(false);
  }, [location]);

  if (!user) return null;

  return (
    <div className="dashboard-layout">
      {/* Mobile Header */}
      <div className="mobile-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <img src="/favicon.png" alt="IndicSetu Icon" style={{ width: '28px', height: '28px', borderRadius: '6px' }} />
          <span style={{ fontSize: '1.1rem', fontWeight: 800, color: '#fff' }}>IndicSetu</span>
        </div>
        <button onClick={() => setSidebarOpen(true)} style={{ background: 'none', border: 'none', color: '#fff', cursor: 'pointer', padding: '0.25rem' }}>
          <Menu size={24} />
        </button>
      </div>

      {/* Sidebar Overlay */}
      <div className={`sidebar-overlay ${sidebarOpen ? 'open' : ''}`} onClick={() => setSidebarOpen(false)} />

      {/* Sidebar */}
      <aside className={`dashboard-sidebar ${sidebarOpen ? 'open' : ''}`}>
        {/* Logo (Desktop) & Close btn (Mobile) */}
        <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-glass)', flexShrink: 0, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', gap: '0.6rem' }}>
            <img src="/favicon.png" alt="IndicSetu Icon" style={{ width: '24px', height: '24px', borderRadius: '4px', marginTop: '0.1rem' }} />
            <div>
              <div className="text-gradient" style={{ fontSize: '1.2rem', fontWeight: 800 }}>IndicSetu</div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
                {user.plan_slug ? (
                  <span>Plan: <strong style={{ color: 'var(--accent-primary)' }}>{user.plan_slug}</strong></span>
                ) : 'No active plan'}
              </div>
            </div>
          </div>
          {/* Mobile close button (hidden on desktop natively since header has no mobile class) */}
          {sidebarOpen && (
            <button onClick={() => setSidebarOpen(false)} style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer' }}>
              <X size={20} />
            </button>
          )}
        </div>

        {/* Nav */}
        <div style={{ padding: '1rem 0.75rem', display: 'flex', flexDirection: 'column', gap: '0.2rem', flex: 1 }}>

          <SidebarSection label="Build">
            <NavLink to="/dashboard/privacy" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>Privacy &amp; rights</NavLink>
            <NavLink to="/dashboard/keys" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              <Key size={16} /> API Keys
            </NavLink>
            <NavLink to="/dashboard/referrals" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              <Gift size={16} /> Refer & Earn
            </NavLink>
            <NavLink to="/dashboard/history" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              <History size={16} /> Usage
            </NavLink>
            <NavLink to="/dashboard/wallet" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              <Wallet size={16} /> Billing
              {user.wallet_balance > 0 && (
                <span style={{ marginLeft: 'auto', fontSize: '0.72rem', color: 'var(--accent-primary)', background: 'rgba(59,130,246,0.12)', padding: '0.1rem 0.5rem', borderRadius: '99px' }}>
                  {user.wallet_balance.toLocaleString()}
                </span>
              )}
            </NavLink>
            <NavLink to="/dashboard/billing" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              <CreditCard size={16} /> Pricing
            </NavLink>
            {(user.subscription_type === 'business' || user.subscription_type === 'enterprise') && (
              <NavLink to="/dashboard/org" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
                <Building2 size={16} /> Organisation
              </NavLink>
            )}
          </SidebarSection>

          <div style={{ height: '1px', background: 'var(--border-glass)', margin: '0.5rem 0' }} />

          <SidebarSection label="API Playground">
            <div style={{ ...NAV_LINK_STYLE(false), opacity: 0.5, cursor: 'not-allowed' }} title="Coming Soon">
              <MessageSquare size={16} /> Chat Completions
            </div>
            <div style={{ ...NAV_LINK_STYLE(false), opacity: 0.5, cursor: 'not-allowed' }} title="Coming Soon">
              <Volume2 size={16} /> Text to Speech
            </div>
            <div style={{ ...NAV_LINK_STYLE(false), opacity: 0.5, cursor: 'not-allowed' }} title="Coming Soon">
              <Mic size={16} /> Speech to Text
            </div>
            <NavLink to="/dashboard/translate" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              <Languages size={16} /> Translate
            </NavLink>
            <NavLink to="/dashboard/documents" style={({ isActive }) => NAV_LINK_STYLE(isActive)}>
              <FileText size={16} /> Documents
            </NavLink>
            <div style={{ ...NAV_LINK_STYLE(false), opacity: 0.5, cursor: 'not-allowed' }} title="Coming Soon">
              <Video size={16} /> Dubbing
            </div>
          </SidebarSection>

          {/* Admin section */}
          {user.is_admin && (
            <>
              <div style={{ height: '1px', background: 'var(--border-glass)', margin: '0.5rem 0' }} />
              <AdminNavGroup />
            </>
          )}
        </div>

        {/* Footer */}
        <div style={{ padding: '1rem 1.25rem', borderTop: '1px solid var(--border-glass)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexShrink: 0 }}>
          <div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-primary)', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '150px', whiteSpace: 'nowrap' }}>{user.name || user.email}</div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', marginTop: '0.1rem' }}>{user.role}</div>
          </div>
          <button onClick={logout} style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '0.25rem' }} title="Logout">
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      {/* Main */}
      <main className="dashboard-main">
        <div style={{ maxWidth: '1100px', margin: '0 auto' }}>
          {needsNotice && <p role="status">Please <NavLink to="/dashboard/privacy">review the current privacy notice</NavLink> before translating.</p>}
          <Outlet />
        </div>
      </main>
    </div>
  );
}
