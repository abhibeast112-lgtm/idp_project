import { useCallback, useEffect, useState } from 'react';
import { api, clearToken, getToken, setToken, LOGOUT_EVENT } from '../api';
import { AuthContext } from './useAuth';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(() => Boolean(getToken()));

  const logout = useCallback(() => {
    clearToken();
    setUser(null);
  }, []);

  useEffect(() => {
    window.addEventListener(LOGOUT_EVENT, logout);
    if (getToken()) {
      api('/me')
        .then(setUser)
        .catch(() => {})
        .finally(() => setIsLoading(false));
    }
    return () => window.removeEventListener(LOGOUT_EVENT, logout);
  }, [logout]);

  // mode is "demo", "login", "register" or "google"
  const signIn = useCallback(async (mode, fields) => {
    const result = await api(`/auth/${mode}`, { method: 'POST', json: fields });
    setToken(result.access_token);
    setUser(result.user);
  }, []);

  const [dailyState, setDailyState] = useState({ userId: null, data: null });
  const userId = user?.id ?? null;

  const refreshDaily = useCallback(() => {
    if (userId === null) return Promise.resolve();
    return api('/daily')
      .then((data) => setDailyState({ userId, data }))
      // If the status cannot be read, leave the app open; the server still enforces the lock.
      .catch(() => setDailyState({ userId, data: { locked: false, streak: 0 } }));
  }, [userId]);

  useEffect(() => {
    refreshDaily();
  }, [refreshDaily]);

  const daily = dailyState.userId === userId ? dailyState.data : null;

  const setBalance = useCallback((balance) => {
    setUser((current) => current && { ...current, token_balance: balance });
  }, []);

  return (
    <AuthContext.Provider value={{ user, isLoading, signIn, logout, setBalance, daily, refreshDaily }}>
      {children}
    </AuthContext.Provider>
  );
}
