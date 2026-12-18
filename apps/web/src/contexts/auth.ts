import { createContext, useContext } from 'react';

export interface User {
  id: number;
  email: string;
  name: string | null;
  role: 'developer' | 'admin';
  email_verified: boolean;
  is_admin: boolean;
  // Subscription
  subscription_type: 'personal' | 'business' | 'enterprise' | null;
  billing_cycle: 'monthly' | 'annual' | null;
  plan_slug: string | null;
  subscription_status: 'active' | 'cancelled' | 'expired' | null;
  subscription_expires_at: number | null;
  // Wallet
  wallet_id: number | null;
  wallet_balance: number;
  // Meta
  org_id: number | null;
  org_role?: 'owner' | 'admin' | 'member';
  org_name?: string;
  created_at: number | null;
}

// ── Context type ───────────────────────────────────────────────────────────

interface AuthContextType {
  user: User | null;
  loading: boolean;
  /** Call after receiving a JWT token (login / register) */
  login: (token: string) => Promise<void>;
  logout: () => void;
  /** Re-fetch user from /v1/auth/me — call after plan change, topup, etc. */
  refreshUser: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextType | undefined>(undefined);

// ── Hooks ──────────────────────────────────────────────────────────────────

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}

/** Convenience hook — true if user is logged in and is an admin */
export const useIsAdmin = () => {
  const { user } = useAuth();
  return user?.is_admin ?? false;
};

/** Convenience hook — true if user has an active paid subscription */
export const useHasSubscription = () => {
  const { user } = useAuth();
  return user?.subscription_status === 'active' && user?.plan_slug !== null;
};

/** Convenience hook — current wallet balance (0 if no wallet yet) */
export const useWalletBalance = () => {
  const { user } = useAuth();
  return user?.wallet_balance ?? 0;
};
