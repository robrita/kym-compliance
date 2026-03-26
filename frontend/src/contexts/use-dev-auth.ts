import { createContext, useContext } from "react";

export const STORAGE_KEY = "dev-auth-persona";

export type DevPersona =
  | "admin"
  | "compliance_officer"
  | "account_manager"
  | "maker"
  | "checker"
  | "supervisor"
  | "scheduler";

export interface DevAuthContextValue {
  persona: DevPersona | null;
  isAuthenticated: boolean;
  login: (role: DevPersona) => void;
  logout: () => void;
}

export const DevAuthContext = createContext<DevAuthContextValue | null>(null);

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
