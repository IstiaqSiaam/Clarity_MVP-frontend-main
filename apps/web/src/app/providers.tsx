'use client';

import { useCallback, useEffect, useState } from 'react';
import { AuthContext } from '@/lib/useAuth';
import api, { clearAccessToken, setAccessToken } from '@/lib/api';
import { AuthUser } from '@/lib/types';

export function Providers({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchUserProfile = useCallback(async () => {
    try {
      const response = await api.get('/auth/me');
      setUser(response);
    } catch (error) {
      console.error('Failed to fetch user profile', error);
      clearAccessToken();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    if (token) {
      setAccessToken(token);
      fetchUserProfile();
    } else {
      setLoading(false);
    }
  }, [fetchUserProfile]);

  const login = useCallback(
    async (token: string) => {
      setLoading(true);
      setAccessToken(token);
      await fetchUserProfile();
    },
    [fetchUserProfile]
  );

  const logout = useCallback(() => {
    clearAccessToken();
    setUser(null);
    if (typeof window !== 'undefined') {
      window.location.href = '/auth/login';
    }
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>
  );
}
