import { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { DevPersona } from "../contexts/dev-auth-context";
import { useDevAuth } from "../contexts/use-dev-auth";
import { useTheme } from "../hooks/use-theme";

const PERSONAS: { value: DevPersona; label: string; description: string }[] = [
  { value: "admin", label: "Admin", description: "Full platform access" },
  { value: "compliance_officer", label: "Compliance Officer", description: "Compliance team lead" },
  { value: "account_manager", label: "Account Manager", description: "Partner management" },
  { value: "maker", label: "Maker", description: "Send reviews for approval" },
  { value: "checker", label: "Checker", description: "Approve or reject reviews" },
  { value: "supervisor", label: "Supervisor", description: "Oversight and audit access" },
  { value: "scheduler", label: "Scheduler", description: "Operations scheduling" },
];

const DEFAULT_PERSONA = (
  (import.meta.env.VITE_DEV_PERSONA || "compliance_officer") as string
).toLowerCase() as DevPersona;

export function DevLoginPage() {
  const { login } = useDevAuth();
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const [selected, setSelected] = useState<DevPersona>(DEFAULT_PERSONA);

  const handleLogin = () => {
    login(selected);
    navigate("/", { replace: true });
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-gradient-to-br from-primary-50 via-white to-primary-100 dark:from-[#060F2E] dark:via-[#0B1929] dark:to-[#0E2244]">
      {/* Theme toggle */}
      <button
        onClick={toggleTheme}
        className="absolute right-6 top-6 flex h-9 w-9 items-center justify-center rounded-lg text-navy-500 transition-colors hover:bg-navy-100 dark:text-white/60 dark:hover:bg-white/10"
        title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
        aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
      >
        {theme === "dark" ? (
          <svg
            className="h-5 w-5"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <circle cx="12" cy="12" r="5" />
            <line x1="12" y1="1" x2="12" y2="3" />
            <line x1="12" y1="21" x2="12" y2="23" />
            <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
            <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
            <line x1="1" y1="12" x2="3" y2="12" />
            <line x1="21" y1="12" x2="23" y2="12" />
            <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
            <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
          </svg>
        ) : (
          <svg
            className="h-5 w-5"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
          </svg>
        )}
      </button>

      <div className="w-full max-w-sm px-4">
        {/* Logo & branding */}
        <div className="mb-8 text-center">
          <img
            src="https://vcmthecelebritysource.com/wp-content/uploads/2024/10/Gcash-logo.jpg"
            alt="GCash logo"
            className="mx-auto mb-4 h-14 w-14 rounded-xl bg-white p-1 shadow-md"
          />
          <h1 className="text-xl font-bold text-navy-900 dark:text-white">
            Re-KYM Compliance Platform
          </h1>
          <p className="mt-1 text-sm text-navy-500 dark:text-white/60">Select a role to continue</p>
        </div>

        {/* Login card */}
        <div className="card rounded-2xl p-6">
          {/* Dev-only badge */}
          <div className="mb-5 flex justify-center">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-warning-50 px-3 py-1 text-xs font-medium text-warning-700 dark:bg-warning-900/30 dark:text-warning-400">
              <svg
                className="h-3 w-3"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.5"
              >
                <path d="M12 9v2m0 4h.01M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z" />
              </svg>
              Development Only
            </span>
          </div>

          {/* Role selector */}
          <label
            htmlFor="role-select"
            className="mb-1.5 block text-sm font-medium text-navy-700 dark:text-white/80"
          >
            Role
          </label>
          <select
            id="role-select"
            value={selected}
            onChange={(e) => setSelected(e.target.value as DevPersona)}
            className="mb-2 w-full rounded-lg border border-navy-200 bg-white px-3 py-2.5 text-sm text-navy-900 transition-colors focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20 dark:border-[var(--color-border)] dark:bg-[var(--color-surface)] dark:text-white"
          >
            {PERSONAS.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
          <p className="mb-5 text-xs text-navy-400 dark:text-white/40">
            {PERSONAS.find((p) => p.value === selected)?.description}
          </p>

          {/* Sign in button */}
          <button onClick={handleLogin} className="btn-primary w-full py-2.5">
            Sign In
          </button>
        </div>

        <p className="mt-6 text-center text-xs text-navy-400 dark:text-white/30">
          Each browser tab maintains its own session
        </p>
      </div>
    </div>
  );
}
