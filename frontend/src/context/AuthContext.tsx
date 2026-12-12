import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    role: "recruiter" | "job_seeker";
    company_name?: string;
  }) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem("careermatch_token")
  );
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("careermatch_user");
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(Boolean(token && !user));

  const refreshUser = async () => {
    const stored = localStorage.getItem("careermatch_token");
    if (!stored) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const resp = await api.get<User>("/auth/me");
      setUser(resp.data);
      localStorage.setItem("careermatch_user", JSON.stringify(resp.data));
    } catch {
      localStorage.removeItem("careermatch_token");
      localStorage.removeItem("careermatch_user");
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      refreshUser();
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (email: string, password: string): Promise<User> => {
    const resp = await api.post<{ access_token: string; user: User }>("/auth/login", {
      email,
      password,
    });
    const { access_token, user: u } = resp.data;
    localStorage.setItem("careermatch_token", access_token);
    localStorage.setItem("careermatch_user", JSON.stringify(u));
    setToken(access_token);
    setUser(u);
    return u;
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    role: "recruiter" | "job_seeker";
    company_name?: string;
  }): Promise<User> => {
    const resp = await api.post<{ access_token: string; user: User }>(
      "/auth/register",
      payload
    );
    const { access_token, user: u } = resp.data;
    localStorage.setItem("careermatch_token", access_token);
    localStorage.setItem("careermatch_user", JSON.stringify(u));
    setToken(access_token);
    setUser(u);
    return u;
  };

  const logout = async () => {
    try {
      if (token) {
        await api.post("/auth/logout");
      }
    } catch {
      // ignore network error on logout
    } finally {
      localStorage.removeItem("careermatch_token");
      localStorage.removeItem("careermatch_user");
      setToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{ user, token, loading, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
