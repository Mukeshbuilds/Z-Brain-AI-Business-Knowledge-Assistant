import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiClient } from '../api/client';
import type { AccountType, AuthResponse, RegisterResponse, UserProfile } from '../types';

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  darkMode: boolean;
  toggleDarkMode: () => void;
  login: (email: string, password: string, accountType: AccountType) => Promise<UserProfile>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    department_id?: string;
  }) => Promise<{ emailConfirmationRequired: boolean; message: string }>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(() => {
    const raw = localStorage.getItem('zbrain_user');
    return raw ? JSON.parse(raw) : null;
  });
  const [loading, setLoading] = useState<boolean>(true);
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    return localStorage.getItem('zbrain_theme') === 'dark';
  });

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add('dark');
      localStorage.setItem('zbrain_theme', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('zbrain_theme', 'light');
    }
  }, [darkMode]);

  const refreshUser = async () => {
    const token = localStorage.getItem('zbrain_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await apiClient.get<UserProfile>('/api/auth/me');
      setUser(res.data);
      localStorage.setItem('zbrain_user', JSON.stringify(res.data));
    } catch {
      localStorage.removeItem('zbrain_token');
      localStorage.removeItem('zbrain_user');
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refreshUser();
  }, []);

  const login = async (email: string, password: string, accountType: AccountType) => {
    const res = await apiClient.post<AuthResponse>('/api/auth/login', {
      email,
      password,
      account_type: accountType,
    });
    localStorage.setItem('zbrain_token', res.data.access_token);
    localStorage.setItem('zbrain_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    department_id?: string;
  }) => {
    const res = await apiClient.post<RegisterResponse>('/api/auth/register', payload);
    if (res.data.access_token) {
      localStorage.setItem('zbrain_token', res.data.access_token);
      localStorage.setItem('zbrain_user', JSON.stringify(res.data.user));
      setUser(res.data.user);
    }
    return {
      emailConfirmationRequired: res.data.email_confirmation_required,
      message: res.data.message,
    };
  };

  const logout = async () => {
    try {
      await apiClient.post('/api/auth/logout');
    } catch {
      // ignore
    }
    localStorage.removeItem('zbrain_token');
    localStorage.removeItem('zbrain_user');
    setUser(null);
  };

  const toggleDarkMode = () => setDarkMode((prev) => !prev);

  return (
    <AuthContext.Provider
      value={{ user, loading, darkMode, toggleDarkMode, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
