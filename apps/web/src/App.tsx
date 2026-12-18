import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './contexts/auth';

// Auth pages
import Login from './pages/Login';
import Register from './pages/Register';
import ForgotPassword from './pages/ForgotPassword';

// Dashboard layout
import DashboardLayout from './components/DashboardLayout';

import Translate from './pages/Translate';
import Documents from './pages/Documents';
import Referrals from './pages/Referrals';
import History from './pages/History';
import PrivacyRights from './pages/PrivacyRights';
import WalletPage from './pages/Wallet';
import Billing from './pages/Billing';

// Admin pages
import AdminOverview from './pages/AdminOverview';
import AdminUsers from './pages/AdminUsers';
import AdminSubscriptions from './pages/AdminSubscriptions';
import AdminTransactions from './pages/AdminTransactions';
import AdminUsage from './pages/AdminUsage';
import AdminPlans from './pages/AdminPlans';
import AdminOrgs from './pages/AdminOrgs';
import AdminEconomics from './pages/AdminEconomics';

// ── Route guards ─────────────────────────────────────────────────────────────

function ProtectedRoute({ children, adminOnly = false }: { children: React.ReactNode; adminOnly?: boolean }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh', background: 'var(--bg-primary)', color: 'var(--text-secondary)' }}>
        Loading…
      </div>
    );
  }

  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && !user.is_admin) return <Navigate to="/dashboard" replace />;

  return children;
}

import PublicLayout from './components/PublicLayout';
import Landing from './pages/Landing';
import Pricing from './pages/Pricing';
import Keys from './pages/Keys';
import Organization from './pages/Organization';
import OrgMembers from './pages/OrgMembers';
import PrivacyPolicy from './pages/Privacy';
import TermsAndConditions from './pages/Terms';

// ── App ───────────────────────────────────────────────────────────────────────

export default function App() {
  return (
    <Routes>
      {/* Public Pages */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Landing />} />
        <Route path="/pricing" element={<Pricing />} />
        <Route path="/privacy" element={<PrivacyPolicy />} />
        <Route path="/terms" element={<TermsAndConditions />} />
      </Route>

      {/* Auth */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />

      {/* Dashboard — nested under the sidebar layout */}
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        {/* Core */}
        <Route index element={<Navigate to="translate" replace />} />
        <Route path="translate" element={<Translate />} />
        <Route path="documents" element={<Documents />} />
        <Route path="referrals" element={<Referrals />} />
        <Route path="history" element={<History />} />
        <Route path="privacy" element={<PrivacyRights />} />

        {/* Billing */}
        <Route path="wallet" element={<WalletPage />} />
        <Route path="billing" element={<Billing />} />

        {/* Developer */}
        <Route path="keys" element={<Keys />} />
        <Route path="org" element={<Organization />} />
        <Route path="org/members" element={<OrgMembers />} />

        {/* Admin — nested under /dashboard/admin */}
        <Route path="admin" element={<ProtectedRoute adminOnly><AdminOverview /></ProtectedRoute>} />
        <Route path="admin/users" element={<ProtectedRoute adminOnly><AdminUsers /></ProtectedRoute>} />
        <Route path="admin/subscriptions" element={<ProtectedRoute adminOnly><AdminSubscriptions /></ProtectedRoute>} />
        <Route path="admin/transactions" element={<ProtectedRoute adminOnly><AdminTransactions /></ProtectedRoute>} />
        <Route path="admin/usage" element={<ProtectedRoute adminOnly><AdminUsage /></ProtectedRoute>} />
        <Route path="admin/plans" element={<ProtectedRoute adminOnly><AdminPlans /></ProtectedRoute>} />
        <Route path="admin/orgs" element={<ProtectedRoute adminOnly><AdminOrgs /></ProtectedRoute>} />
        <Route path="admin/economics" element={<ProtectedRoute adminOnly><AdminEconomics /></ProtectedRoute>} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
