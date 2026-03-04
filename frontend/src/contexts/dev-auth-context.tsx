import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";

const STORAGE_KEY = "dev-auth-persona";

export type DevPersona =
  | "admin"
  | "compliance_officer"
  | "account_manager"
  | "maker"
  | "checker"
  | "supervisor"
  | "scheduler";

interface DevAuthContextValue {
  persona: DevPersona | null;
  isAuthenticated: boolean;
  login: (role: DevPersona) => void;
  logout: () => void;
}

const DevAuthContext = createContext<DevAuthContextValue | null>(null);

export function DevAuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [persona, setPersona] = useState<DevPersona | null>(() => {
    const stored = sessionStorage.getItem(STORAGE_KEY);
    return stored ? (stored as DevPersona) : null;
  });

  const login = useCallback(
    (role: DevPersona) => {
      sessionStorage.setItem(STORAGE_KEY, role);
      setPersona(role);
      queryClient.clear();
    },
    [queryClient],
  );

  const logout = useCallback(() => {
    sessionStorage.removeItem(STORAGE_KEY);
    setPersona(null);
    queryClient.clear();
  }, [queryClient]);

  const value = useMemo<DevAuthContextValue>(
    () => ({
      persona,
      isAuthenticated: persona !== null,
      login,
      logout,
    }),
    [persona, login, logout],
  );

  return <DevAuthContext.Provider value={value}>{children}</DevAuthContext.Provider>;
}

const NOOP_VALUE: DevAuthContextValue = {
  persona: null,
  isAuthenticated: false,
  login: () => {},
  logout: () => {},
};

export function useDevAuth(): DevAuthContextValue {
  const ctx = useContext(DevAuthContext);
  return ctx ?? NOOP_VALUE;
}

/** Read the active persona directly from sessionStorage (works outside React). */
export function getActivePersona(): DevPersona | null {
  return sessionStorage.getItem(STORAGE_KEY) as DevPersona | null;
}
