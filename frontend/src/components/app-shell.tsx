import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useState, type ReactNode } from "react";
import { useTheme } from "../hooks/use-theme";
import { useEffectiveAccess } from "../hooks/use-partners";
import type { DevPersona } from "../contexts/dev-auth-context";
import { useDevAuth } from "../contexts/use-dev-auth";

const PERSONA_DISPLAY: Record<string, { name: string; department: string }> = {
  admin: { name: "Admin User", department: "Platform Admin" },
  compliance_officer: { name: "Compliance Officer", department: "Compliance Team" },
  account_manager: { name: "Account Manager", department: "Partner Management" },
  maker: { name: "Maker", department: "Compliance Team" },
  checker: { name: "Checker", department: "Compliance Team" },
  supervisor: { name: "Supervisor", department: "Compliance Team" },
  scheduler: { name: "Scheduler", department: "Operations" },
};

interface NavItem {
  to: string;
  label: string;
  icon: ReactNode;
  capability?: string;
}

const navItems: NavItem[] = [
  {
    to: "/",
    label: "Dashboard",
    capability: "route:dashboard:view",
    icon: (
      <svg
        className="h-4 w-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      >
        <path d="M3 13h8V3H3zM13 21h8v-6h-8zM13 11h8V3h-8zM3 21h8v-6H3z" />
      </svg>
    ),
  },
  {
    to: "/partners",
    label: "Partners",
    capability: "route:partners:view",
    icon: (
      <svg
        className="h-4 w-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      >
        <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
        <circle cx="9" cy="7" r="4" />
        <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
        <path d="M16 3.13a4 4 0 0 1 0 7.75" />
      </svg>
    ),
  },

  {
    to: "/tracker",
    label: "Tracker",
    capability: "route:tracker:view",
    icon: (
      <svg
        className="h-4 w-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      >
        <rect x="3" y="4" width="18" height="16" rx="2" />
        <path d="M7 9h10" />
        <path d="M7 13h6" />
        <circle cx="17" cy="13" r="1" />
      </svg>
    ),
  },

  {
    to: "/audit",
    label: "Audit Log",
    capability: "route:audit:view",
    icon: (
      <svg
        className="h-4 w-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      >
        <circle cx="11" cy="11" r="8" />
        <line x1="21" y1="21" x2="16.65" y2="16.65" />
      </svg>
    ),
  },
  {
    to: "/configuration",
    label: "Configuration",
    capability: "route:configuration:view",
    icon: (
      <svg
        className="h-4 w-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      >
        <circle cx="12" cy="12" r="3" />
        <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h.01a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
      </svg>
    ),
  },
];

const IS_DEV_AUTH = (import.meta.env.VITE_AUTH_MODE || "api").toLowerCase() === "dev";

export function AppShell() {
  const [collapsed, setCollapsed] = useState(false);
  const { theme, toggleTheme } = useTheme();
  const { data: effectiveAccess } = useEffectiveAccess();
  const capabilities = new Set(effectiveAccess?.capabilities ?? []);
  const visibleNavItems = navItems.filter((item) => {
    if (!item.capability) {
      return true;
    }
    return capabilities.has(item.capability);
  });

  const devAuth = useDevAuth();
  const navigate = useNavigate();
  const activePersona: DevPersona = (devAuth.persona ?? "admin") as DevPersona;
  const currentPersona = PERSONA_DISPLAY[activePersona] ?? PERSONA_DISPLAY.admin;

  const handleLogout = () => {
    devAuth.logout();
    navigate("/dev-login", { replace: true });
  };

  return (
    <div className="flex h-screen bg-surface dark:bg-[var(--color-surface)]">
      {/* Sidebar */}
      <aside
        className={`hidden flex-shrink-0 border-r border-white/20 dark:border-white/10 bg-gradient-to-b from-primary-600 to-primary-700 dark:from-[#060F2E] dark:to-[#0B1929] transition-all duration-200 md:flex md:flex-col ${
          collapsed ? "w-16" : "w-64"
        }`}
      >
        {/* Brand header */}
        <div
          className={`flex h-16 items-center border-b border-white/10 ${collapsed ? "justify-center px-2" : "justify-between px-5"}`}
        >
          {!collapsed && (
            <>
              <img
                src="https://vcmthecelebritysource.com/wp-content/uploads/2024/10/Gcash-logo.jpg"
                alt="GCash logo"
                className="h-9 w-9 flex-shrink-0 rounded-lg bg-white p-0.5 shadow-sm"
              />
              <button
                onClick={() => setCollapsed(true)}
                className="flex h-8 w-8 items-center justify-center rounded-lg text-white/70 transition-colors hover:bg-white/10 hover:text-white"
                title="Collapse sidebar"
              >
                <svg
                  className="h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path d="M11 19l-7-7 7-7" />
                  <path d="M18 19l-7-7 7-7" />
                </svg>
              </button>
            </>
          )}
          {collapsed && (
            <button
              onClick={() => setCollapsed(false)}
              className="flex h-8 w-8 items-center justify-center rounded-lg text-white/70 transition-colors hover:bg-white/10 hover:text-white"
              title="Expand sidebar"
            >
              <svg
                className="h-4 w-4 rotate-180"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <path d="M11 19l-7-7 7-7" />
                <path d="M18 19l-7-7 7-7" />
              </svg>
            </button>
          )}
        </div>

        {/* Nav links */}
        <nav className="flex-1 space-y-1 px-2 py-4">
          {visibleNavItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                isActive
                  ? `sidebar-link-active ${collapsed ? "justify-center px-0" : ""}`
                  : `sidebar-link ${collapsed ? "justify-center px-0" : ""}`
              }
              title={collapsed ? item.label : undefined}
            >
              <span className="flex-shrink-0">{item.icon}</span>
              {!collapsed && item.label}
            </NavLink>
          ))}
        </nav>

        {/* User footer */}
        <div className={`border-t border-white/10 py-3 ${collapsed ? "px-2" : "px-4"}`}>
          <div className={`flex items-center ${collapsed ? "justify-center" : "gap-3"}`}>
            <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-white/20 text-sm font-medium text-white">
              {currentPersona.name.charAt(0)}
            </div>
            {!collapsed && (
              <div className="min-w-0 flex-1 text-sm">
                <p className="font-medium text-white">{currentPersona.name}</p>
                <p className="text-xs text-white/60 dark:text-white/70">
                  {currentPersona.department}
                </p>
              </div>
            )}
            {!collapsed && IS_DEV_AUTH && (
              <button
                onClick={handleLogout}
                className="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg text-white/50 transition-colors hover:bg-white/10 hover:text-white"
                title="Sign out"
                aria-label="Sign out"
              >
                <svg
                  className="h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                  <polyline points="16 17 21 12 16 7" />
                  <line x1="21" y1="12" x2="9" y2="12" />
                </svg>
              </button>
            )}
          </div>
          {collapsed && IS_DEV_AUTH && (
            <button
              onClick={handleLogout}
              className="mt-2 flex h-7 w-7 mx-auto items-center justify-center rounded-lg text-white/50 transition-colors hover:bg-white/10 hover:text-white"
              title="Sign out"
              aria-label="Sign out"
            >
              <svg
                className="h-4 w-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                <polyline points="16 17 21 12 16 7" />
                <line x1="21" y1="12" x2="9" y2="12" />
              </svg>
            </button>
          )}
        </div>
      </aside>

      {/* Main content */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Top header */}
        <header className="flex h-16 items-center justify-between border-b border-navy-200 bg-white px-6 dark:border-[var(--color-border)] dark:bg-[var(--color-surface-card)]">
          <h1 className="text-lg font-semibold text-navy-900 dark:text-[var(--color-text)]">
            Re-KYM Compliance Platform
          </h1>
          <div className="flex items-center gap-4">
            <button
              onClick={toggleTheme}
              className="flex h-9 w-9 items-center justify-center rounded-lg text-navy-600 transition-colors hover:bg-navy-100 dark:text-[var(--color-text-secondary)] dark:hover:bg-white/10"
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
          </div>
        </header>

        {/* Scrollable page area */}
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
