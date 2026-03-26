import { useCallback, useMemo, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  DevAuthContext,
  STORAGE_KEY,
  type DevAuthContextValue,
  type DevPersona,
} from "./use-dev-auth";

export type { DevPersona } from "./use-dev-auth";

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
