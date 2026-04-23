import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { api, getToken, setToken as saveToken } from "./api";

interface User {
  id: number;
  email: string;
  full_name: string | null;
}

interface AuthCtx {
  token: string | null;
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName?: string) => Promise<void>;
  logout: () => void;
}

const Ctx = createContext<AuthCtx | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setTokenState] = useState<string | null>(() => getToken());
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    if (!token) {
      setUser(null);
      return;
    }
    api
      .get<User>("/auth/me")
      .then((r) => setUser(r.data))
      .catch(() => {
        saveToken(null);
        setTokenState(null);
      });
  }, [token]);

  const login = useCallback(async (email: string, password: string) => {
    const r = await api.post<{ access_token: string }>("/auth/login", { email, password });
    saveToken(r.data.access_token);
    setTokenState(r.data.access_token);
  }, []);

  const register = useCallback(
    async (email: string, password: string, fullName?: string) => {
      const r = await api.post<{ access_token: string }>("/auth/register", {
        email,
        password,
        full_name: fullName,
      });
      saveToken(r.data.access_token);
      setTokenState(r.data.access_token);
    },
    []
  );

  const logout = useCallback(() => {
    saveToken(null);
    setTokenState(null);
    setUser(null);
  }, []);

  const value = useMemo<AuthCtx>(
    () => ({ token, user, login, register, logout }),
    [token, user, login, register, logout]
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
