import { useState, useEffect } from 'react';
import { API_BASE } from '../config';

export const useAuth = () => {
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [userId, setUserId] = useState<string | null>(localStorage.getItem('user_id'));

  useEffect(() => {
    if (token) {
      localStorage.setItem('token', token);
    } else {
      localStorage.removeItem('token');
    }
  }, [token]);

  useEffect(() => {
    if (userId) {
      localStorage.setItem('user_id', userId);
    } else {
      localStorage.removeItem('user_id');
    }
  }, [userId]);

  const login = async (id: string, pass: string) => {
    try {
      // Stub for actual API call to /auth/login
      const res = await fetch(`${API_BASE}/auth/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: id, password: pass }),
      });
      if (res.ok) {
        const data = await res.json();
        setToken(data.access_token);
        setUserId(id);
        return true;
      }
      return false;
    } catch (e) {
      console.error(e);
      return false;
    }
  };

  const register = async (id: string, pass: string) => {
    try {
      const res = await fetch(`${API_BASE}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: id, password: pass }),
      });
      if (res.ok) {
        const data = await res.json();
        setToken(data.access_token);
        setUserId(id);
        return true;
      }
      return false;
    } catch (e) {
      console.error(e);
      return false;
    }
  };

  const logout = () => {
    setToken(null);
    setUserId(null);
  };

  return { token, userId, setToken, setUserId, login, register, logout, isAuthenticated: !!token };
};
