import { useState, useEffect, useCallback } from 'react';
import type { ReactNode } from 'react';
import { api, setToken, clearToken, getToken } from '../api/client';
import { AuthContext } from './auth';
import type { User } from './auth';

// ── Provider ───────────────────────────────────────────────────────────────

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchUser = useCallback(async () => {
    try {
      // Use the extended v1 endpoint for full profile including wallet & subscription
      const data = await api.v1.auth.me();
      setUser(data as User);
    } catch {
      clearToken();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  // On mount, restore session if token present
  useEffect(() => {
    if (getToken()) {
      fetchUser();
    } else {
      setLoading(false);
    }
  }, [fetchUser]);

  const login = async (token: string) => {
    setToken(token);
    await fetchUser();
  };

  const logout = () => {
    clearToken();
    setUser(null);
  };

  const refreshUser = async () => {
    if (getToken()) {
      await fetchUser();
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}
