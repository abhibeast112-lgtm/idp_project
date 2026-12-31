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

  const setBalance = useCallback((balance) => {
    setUser((current) => current && { ...current, token_balance: balance });
  }, []);

  return (
    <AuthContext.Provider value={{ user, isLoading, signIn, logout, setBalance }}>
      {children}
    </AuthContext.Provider>
  );
}
