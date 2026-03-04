import { getActivePersona } from "../contexts/dev-auth-context";
import { captureClientError } from "./telemetry-client";

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";
const AUTH_MODE = (import.meta.env.VITE_AUTH_MODE || "api").toLowerCase();

type PersonaHeaders = {
  userId: string;
  roles: string;
};

export const DEV_PERSONA_HEADERS: Record<string, PersonaHeaders> = {
  admin: { userId: "dev-admin", roles: "admin" },
  compliance_officer: { userId: "dev-compliance-officer", roles: "compliance_officer" },
  account_manager: { userId: "dev-account-manager", roles: "account_manager" },
  maker: { userId: "dev-maker", roles: "maker" },
  checker: { userId: "dev-checker", roles: "checker" },
  supervisor: { userId: "dev-supervisor", roles: "supervisor" },
  scheduler: { userId: "dev-scheduler", roles: "scheduler" },
};

function buildHeaders(options?: RequestInit): HeadersInit {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options?.headers as Record<string, string> | undefined),
  };

  if (AUTH_MODE === "dev") {
    const active = getActivePersona();
    if (active) {
      const persona = DEV_PERSONA_HEADERS[active] ?? DEV_PERSONA_HEADERS.admin;
      headers["X-User-Id"] = persona.userId;
      headers["X-User-Type"] = "internal";
      headers["X-User-Roles"] = persona.roles;
    }
  }

  return headers;
}

export async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const method = options?.method || "GET";

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: buildHeaders(options),
    });
  } catch (error) {
    captureClientError({
      kind: "network",
      message: error instanceof Error ? error.message : "Network request failed",
      stack: error instanceof Error ? error.stack : undefined,
      metadata: {
        method,
        path,
      },
    });
    throw error;
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unknown error" }));
    const message = error.detail || `HTTP ${response.status}`;
    if (response.status >= 500) {
      captureClientError({
        kind: "api",
        message,
        metadata: {
          method,
          path,
          status: response.status,
        },
      });
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}
