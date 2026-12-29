"use client";

import { createContext, useContext, useState, useEffect, ReactNode } from "react";
import { authApi, User } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (user: User, token: string) => void;
  logout: () => void;
  isAdmin: boolean;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let active = true;
    let latestRequest = 0;
    const supabase = createClient();

    const syncSession = async (accessToken: string | null) => {
      const requestId = ++latestRequest;
      setToken(accessToken);

      if (!accessToken) {
        setUser(null);
        setIsLoading(false);
        return;
      }

      try {
        const profile = await authApi.currentUser(accessToken);
        if (active && requestId === latestRequest) {
          setUser(["admin", "manager"].includes(profile.role) ? profile : null);
          if (!["admin", "manager"].includes(profile.role)) setToken(null);
        }
      } catch {
        if (active && requestId === latestRequest) {
          setUser(null);
          setToken(null);
        }
      } finally {
        if (active && requestId === latestRequest) setIsLoading(false);
      }
    };

    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, session) => {
      if (event !== "INITIAL_SESSION") {
        void Promise.resolve().then(() => syncSession(session?.access_token ?? null));
      }
    });

    void supabase.auth.getSession().then(({ data, error }) => {
      void syncSession(error ? null : data.session?.access_token ?? null);
    }).catch(() => {
      void syncSession(null);
    });

    return () => {
      active = false;
      subscription.unsubscribe();
    };
  }, []);

  const login = (user: User, token: string) => {
    setUser(user);
    setToken(token);
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    void createClient().auth.signOut();
  };

  const isAdmin = user?.role === "admin";

  return (
    <AuthContext.Provider value={{ user, token, login, logout, isAdmin, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
