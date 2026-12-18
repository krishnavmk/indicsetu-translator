const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:5001';
const TOKEN_KEY = 'indicsetu_token';

export const isBillingConfigured = Boolean(import.meta.env.VITE_RAZORPAY_KEY);

// ── Token helpers ──────────────────────────────────────────────────────────

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

// ── Core fetch helper ──────────────────────────────────────────────────────

async function fetchWithAuth(endpoint: string, options: RequestInit = {}) {
  const token = getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };

  const response = await fetch(`${API_BASE}${endpoint}`, { ...options, headers });

  if (!response.ok) {
    // Auto-logout on expired/invalid JWT (skip for auth endpoints to avoid redirect loops)
    if (response.status === 401 && token && !endpoint.startsWith('/auth/') && !endpoint.startsWith('/v1/auth/')) {
      clearToken();
      window.location.href = '/login';
      throw new Error('Session expired. Please log in again.');
    }
    const error = await response.json().catch(() => ({}));
    throw new Error((error as any).detail || `HTTP Error ${response.status}`);
  }

  return response.json();
}

// ── Query string builder ───────────────────────────────────────────────────

function qs(params: Record<string, string | number | boolean | undefined | null>): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') p.append(k, String(v));
  }
  const s = p.toString();
  return s ? `?${s}` : '';
}

// ── Types ──────────────────────────────────────────────────────────────────

export interface Plan {
  id: number;
  slug: string;
  name: string;
  subscription_type: 'personal' | 'business' | 'enterprise';
  billing_cycle: 'monthly' | 'annual';
  price_inr: number;
  annual_equivalent_inr: number | null;
  annual_discount_pct: number;
  monthly_credits: number;
  features: string[];
  is_active: boolean;
}

export interface Wallet {
  id: number;
  balance: number;
  total_granted: number;
  total_purchased: number;
  total_used: number;
  last_updated: number;
}

export interface CreditTransaction {
  type: string;
  amount: number;
  balance_after: number;
  ref_id: string | null;
  description: string | null;
  expires_at: number | null;
  created_at: number;
}

export interface HistoryItem {
  id: number;
  source_lang: string;
  target_lang: string;
  input_chars: number;
  credits_charged: number;
  model: string;
  processing_ms: number;
  is_saved: boolean;
  status: string;
  created_at: number;
}

export interface Notification {
  id: number;
  type: string;
  title: string;
  body: string | null;
  is_read: boolean;
  created_at: number;
}

export interface OrgMember {
  user_id: number;
  email: string;
  name: string | null;
  role: 'owner' | 'admin' | 'member';
  joined_at: number;
}

// ── API surface ────────────────────────────────────────────────────────────

export const api = {

  // ── Legacy auth (keep for existing Login/Register pages) ────────────────
  auth: {
    register: (data: { email: string; password: string; referral_code?: string; privacy_acknowledged: boolean; notice_version: string; adult_confirmed?: boolean }) =>
      fetchWithAuth('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
    login: (data: { email: string; password: string }) =>
      fetchWithAuth('/auth/login', { method: 'POST', body: JSON.stringify(data) }),
    /** Basic /auth/me — role + is_admin only. Use v1.auth.me() for full profile. */
    me: () => fetchWithAuth('/auth/me'),
  },

  // ── v1 Auth ─────────────────────────────────────────────────────────────
  v1: {
    privacy: {
      notice: () => fetchWithAuth('/v1/privacy/notice'),
      state: () => fetchWithAuth('/v1/privacy/state'),
      withdraw: () => fetchWithAuth('/v1/privacy/withdraw', { method: 'POST' }),
      acknowledge: (notice_version: string, adult_confirmed: boolean) => fetchWithAuth('/v1/privacy/acknowledge', { method: 'POST', body: JSON.stringify({ notice_version, acknowledged: true, adult_confirmed }) }),
      export: () => fetchWithAuth('/v1/privacy/export'),
      correctName: (name: string) => fetchWithAuth('/v1/privacy/profile', { method: 'PATCH', body: JSON.stringify({ name }) }),
      closeAccount: () => fetchWithAuth('/v1/privacy/account', { method: 'DELETE' }),
      list: () => fetchWithAuth('/v1/privacy/requests'),
      submit: (kind: string, details: string) => fetchWithAuth('/v1/privacy/requests', { method: 'POST', body: JSON.stringify({ kind, details }) }),
      adminList: () => fetchWithAuth('/v1/admin/privacy/requests'),
      resolve: (id: number, status: string, response: string) => fetchWithAuth(`/v1/admin/privacy/requests/${id}`, { method: 'PATCH', body: JSON.stringify({ status, response }) }),
    },
    auth: {
      /** Extended /v1/auth/me — includes subscription, plan_slug, wallet_balance */
      me: () => fetchWithAuth('/v1/auth/me'),
      forgotPassword: (email: string) =>
        fetchWithAuth('/v1/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) }),
      resetPassword: (token: string, new_password: string) =>
        fetchWithAuth('/v1/auth/reset-password', { method: 'POST', body: JSON.stringify({ token, new_password }) }),
    },

    // ── Plans ──────────────────────────────────────────────────────────────
    plans: {
      list: (params?: { subscription_type?: string; billing_cycle?: string }) =>
        fetchWithAuth(`/v1/plans${qs(params ?? {})}`),
    },

    // ── Wallet ─────────────────────────────────────────────────────────────
    wallet: {
      get: (): Promise<{ wallet: Wallet | null; transactions: CreditTransaction[] }> =>
        fetchWithAuth('/v1/wallet'),
      topup: (amount_inr: number) =>
        fetchWithAuth('/v1/wallet/topup', { method: 'POST', body: JSON.stringify({ amount_inr }) }),
      verifyTopup: (data: { razorpay_payment_id: string; razorpay_order_id: string; razorpay_signature: string; }) =>
        fetchWithAuth('/v1/wallet/topup/verify', { method: 'POST', body: JSON.stringify(data) }),
    },

    // ── Translate ──────────────────────────────────────────────────────────
    translate: {
      run: (data: {
        text: string;
        source_lang?: string;
        target_lang: string;
        preserve_entities?: string[];
        preserve_technical_terms?: boolean;
        mixed_language_support?: boolean;
      }) => fetchWithAuth('/v1/translate', { method: 'POST', body: JSON.stringify(data) }),

      estimate: (data: { text: string; source_lang?: string; target_lang: string }) =>
        fetchWithAuth('/v1/translate/estimate', { method: 'POST', body: JSON.stringify(data) }),

      documentStream: (file: File, targetLang: string, sourceLang = 'auto'): Promise<Response> => {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('target_lang', targetLang);
        formData.append('source_lang', sourceLang);
        const token = getToken();
        const headers: Record<string, string> = {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        };
        return fetch(`${API_BASE}/v1/translate/document/stream`, {
          method: 'POST',
          headers,
          body: formData,
        });
      },

      documentFile: (file: File, targetLang: string, sourceLang = 'auto'): Promise<Response> => {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('target_lang', targetLang);
        formData.append('source_lang', sourceLang);
        const token = getToken();
        const headers: Record<string, string> = {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        };
        return fetch(`${API_BASE}/v1/translate/document/file`, {
          method: 'POST',
          headers,
          body: formData,
        });
      },

      documentEstimate: async (file: File): Promise<{ total_chars: number; estimated_credits: number; can_translate: boolean }> => {
        const formData = new FormData();
        formData.append('file', file);
        const token = getToken();
        const headers: Record<string, string> = {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        };
        const response = await fetch(`${API_BASE}/v1/translate/document/estimate`, {
          method: 'POST',
          headers,
          body: formData,
        });
        if (!response.ok) {
          throw new Error('Failed to estimate document cost');
        }
        return response.json();
      },
    },
    
    // ── Referrals ──────────────────────────────────────────────────────────
    referrals: {
      get: () => fetchWithAuth('/v1/referrals'),
    },

    // ── History ────────────────────────────────────────────────────────────
    history: {
      list: (params?: {
        page?: number;
        page_size?: number;
        search?: string;
        target_lang?: string;
        saved_only?: boolean;
      }): Promise<{ items: HistoryItem[]; total: number; page: number; page_size: number }> =>
        fetchWithAuth(`/v1/history${qs(params ?? {})}`),

      toggleSave: (id: number) =>
        fetchWithAuth(`/v1/history/${id}/save`, { method: 'PATCH' }),

      delete: (id: number) =>
        fetchWithAuth(`/v1/history/${id}`, { method: 'DELETE' }),
    },

    // ── Subscribe ──────────────────────────────────────────────────────────
    subscribe: {
      create: (data: {
        plan_slug: string;
        billing_cycle?: 'monthly' | 'annual';
        razorpay_payment_id?: string;
        razorpay_order_id?: string;
        razorpay_signature?: string;
      }) => fetchWithAuth('/v1/subscribe', { method: 'POST', body: JSON.stringify(data) }),

      cancel: () =>
        fetchWithAuth('/v1/subscribe/cancel', { method: 'POST' }),

      change: (plan_slug: string, billing_cycle: 'monthly' | 'annual' = 'monthly') =>
        fetchWithAuth('/v1/subscribe/change', { method: 'POST', body: JSON.stringify({ plan_slug, billing_cycle }) }),
    },

    // ── API Keys ───────────────────────────────────────────────────────────
    apiKeys: {
      list: () => fetchWithAuth('/api_keys'),
      analytics: () => fetchWithAuth('/v1/api-keys/analytics'),
      create: (data: { name: string }) => fetchWithAuth('/api_keys', { method: 'POST', body: JSON.stringify(data) }),
      update: (key: string, data: { name?: string; is_active?: boolean }) =>
        fetchWithAuth(`/v1/api-keys/${key}`, { method: 'PATCH', body: JSON.stringify(data) }),
      delete: (key: string) =>
        fetchWithAuth(`/v1/api-keys/${key}`, { method: 'DELETE' }),
    },

    // ── Organisations ──────────────────────────────────────────────────────
    orgs: {
      create: (data: { name: string; billing_email?: string; gst_number?: string }) =>
        fetchWithAuth('/v1/orgs', { method: 'POST', body: JSON.stringify(data) }),
      members: (org_id: number): Promise<{ members: OrgMember[] }> =>
        fetchWithAuth(`/v1/orgs/${org_id}/members`),
      invite: (org_id: number, data: { email: string; role?: 'admin' | 'member' }) =>
        fetchWithAuth(`/v1/orgs/${org_id}/members`, { method: 'POST', body: JSON.stringify(data) }),
      remove: (org_id: number, user_id: number) =>
        fetchWithAuth(`/v1/orgs/${org_id}/members/${user_id}`, { method: 'DELETE' }),
    },

    // ── Notifications ──────────────────────────────────────────────────────
    notifications: {
      list: (): Promise<{ notifications: Notification[] }> =>
        fetchWithAuth('/v1/notifications'),
      markRead: (id: number) =>
        fetchWithAuth(`/v1/notifications/${id}/read`, { method: 'PATCH' }),
    },

    // ── Admin ──────────────────────────────────────────────────────────────
    admin: {
      overview: () => fetchWithAuth('/v1/admin/overview'),

      users: {
        list: (params?: { page?: number; page_size?: number; search?: string; role?: string }) =>
          fetchWithAuth(`/v1/admin/users${qs(params ?? {})}`),
        get: (id: number) => fetchWithAuth(`/v1/admin/users/${id}`),
        adjustCredits: (id: number, amount: number, reason: string) =>
          fetchWithAuth(`/v1/admin/users/${id}/adjust-credits`, {
            method: 'POST', body: JSON.stringify({ amount, reason }),
          }),
        assignPlan: (id: number, plan_slug: string, billing_cycle: string, notes?: string) =>
          fetchWithAuth(`/v1/admin/users/${id}/assign-plan`, {
            method: 'POST', body: JSON.stringify({ plan_slug, billing_cycle, notes }),
          }),
        addNote: (id: number, note: string) =>
          fetchWithAuth(`/v1/admin/users/${id}/notes`, {
            method: 'POST', body: JSON.stringify({ note }),
          }),
      },

      orgs: {
        list: (params?: { page?: number; page_size?: number }) =>
          fetchWithAuth(`/v1/admin/orgs${qs(params ?? {})}`),
      },

      subscriptions: {
        list: (params?: { status?: string; page?: number; page_size?: number }) =>
          fetchWithAuth(`/v1/admin/subscriptions${qs(params ?? {})}`),
      },

      transactions: {
        list: (params?: { page?: number; page_size?: number; tx_type?: string; user_email?: string }) =>
          fetchWithAuth(`/v1/admin/transactions${qs(params ?? {})}`),
      },

      usage: {
        list: (params?: { page?: number; page_size?: number; from_ts?: number; to_ts?: number }) =>
          fetchWithAuth(`/v1/admin/usage${qs(params ?? {})}`),
      },

      plans: {
        list: () => fetchWithAuth('/v1/admin/plans'),
        update: (id: number, data: {
          name?: string;
          price_inr?: number;
          annual_equivalent_inr?: number;
          annual_discount_pct?: number;
          monthly_credits?: number;
          purchased_credits_validity_days?: number;
          features_json?: string;
          is_active?: boolean;
        }) => fetchWithAuth(`/v1/admin/plans/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
      },

      apiKeys: {
        revoke: (key: string) =>
          fetchWithAuth(`/v1/admin/api-keys/${key}/revoke`, { method: 'POST' }),
      },

      /** Legacy analytics (existing AdminAnalytics page) */
      analytics: () => fetchWithAuth('/analytics'),
    },
  },

  // ── Legacy endpoints (kept for existing pages) ───────────────────────────
  keys: {
    list: () => fetchWithAuth('/api_keys'),
    create: () => fetchWithAuth('/api_keys', { method: 'POST' }),
  },
  user: {
    analytics: () => fetchWithAuth('/user/analytics'),
    logs: (sourceLang?: string, targetLang?: string, apiKey?: string, startDate?: number, endDate?: number) =>
      fetchWithAuth(`/user/logs${qs({ source_lang: sourceLang, target_lang: targetLang, api_key: apiKey, start_date: startDate, end_date: endDate })}`),
  },
  admin: {
    analytics: () => fetchWithAuth('/analytics'),
  },
  pricing: {
    plans: () => fetchWithAuth('/pricing/plans'),
  },
  billing: {
    createRazorpayOrder: (apiKey: string, planId: number) =>
      fetchWithAuth('/billing/razorpay/order', { method: 'POST', body: JSON.stringify({ api_key: apiKey, plan_id: planId }) }),
    verifyRazorpayPayment: (data: {
      api_key: string;
      razorpay_payment_id: string;
      razorpay_order_id: string;
      razorpay_signature: string;
      plan_id: number;
    }) => fetchWithAuth('/billing/razorpay/verify', { method: 'POST', body: JSON.stringify(data) }),
  },
  playground: {
    translate: async (text: string, sourceLang: string, targetLang: string, apiKey: string) => {
      const res = await fetch(`${API_BASE}/translate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-api-key': apiKey },
        body: JSON.stringify({ text, sourceLang, targetLang, preserveEntities: [] }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error((err as any).detail || 'Translation failed');
      }
      return res.json();
    },
  },
};
