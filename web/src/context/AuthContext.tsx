import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { api, getToken, setToken } from "../api/client";
import type { User } from "../api/types";

interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string, name?: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

// The JWT payload already carries id/email/name (app/api.py issues it that
// way so the API never needs a DB round trip per request). Decoding it
// here is purely to restore "who's logged in" for the UI after a page
// reload - it is never trusted for an actual authorization decision, that
// check always happens server-side on every request.
function decodeUserFromToken(token: string): User | null {
  try {
    const payloadBase64 = token.split(".")[1];
    const json = atob(payloadBase64.replace(/-/g, "+").replace(/_/g, "/"));
    const payload = JSON.parse(json) as { user_id: number; email: string; name: string | null };
    return { id: payload.user_id, email: payload.email, name: payload.name ?? null };
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const token = getToken();
    return token ? decodeUserFromToken(token) : null;
  });

  const login = async (email: string, password: string) => {
    const response = await api.login({ email, password });
    setToken(response.token);
    setUser(response.user);
  };

  const signup = async (email: string, password: string, name?: string) => {
    const response = await api.signup({ email, password, name });
    setToken(response.token);
    setUser(response.user);
  };

  const logout = async () => {
    try {
      await api.logout();
    } finally {
      // Stateless JWT: nothing server-side to invalidate, discarding the
      // local token is what actually logs the user out (app/api.py's
      // /auth/logout docstring explains the same choice server-side).
      setToken(null);
      setUser(null);
    }
  };

  const value = useMemo(
    () => ({ user, isAuthenticated: user !== null, login, signup, logout }),
    [user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
