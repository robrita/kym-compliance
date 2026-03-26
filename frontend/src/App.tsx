import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/app-shell";
import { DevAuthProvider } from "./contexts/dev-auth-context";
import { useDevAuth } from "./contexts/use-dev-auth";
import { DashboardPage } from "./pages/dashboard.page";
import { DevLoginPage } from "./pages/dev-login.page";
import { AuditLogViewerPage } from "./features/admin-dashboard/pages/audit-log-viewer.page";
import { PartnersPage } from "./pages/partners.page";
import { ConfigurationPage } from "./pages/partner-workflow-admin.page";
import { TrackerPage } from "./pages/tracker.page";
import { captureClientError } from "./services/telemetry-client";
import { useEffectiveAccess } from "./hooks/use-partners";

function getErrorMessage(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  if (typeof error === "string") {
    return error;
  }
  return "Unknown query error";
}

const queryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (error, query) => {
      captureClientError({
        kind: "query",
        message: getErrorMessage(error),
        metadata: {
          queryKey: query.queryKey,
        },
      });
    },
  }),
  mutationCache: new MutationCache({
    onError: (error, _variables, _context, mutation) => {
      captureClientError({
        kind: "mutation",
        message: getErrorMessage(error),
        metadata: {
          mutationKey: mutation.options.mutationKey,
        },
      });
    },
  }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
});

const IS_DEV_AUTH = (import.meta.env.VITE_AUTH_MODE || "api").toLowerCase() === "dev";

export function App() {
  function DevAuthGuard({ children }: { children: JSX.Element }) {
    const { isAuthenticated } = useDevAuth();
    if (!isAuthenticated) {
      return <Navigate to="/dev-login" replace />;
    }
    return children;
  }

  function AppRoutes() {
    const { data, isLoading, isError, error } = useEffectiveAccess();

    if (isLoading) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center bg-white dark:bg-[var(--color-surface)]">
          <div className="relative mb-6 flex items-center justify-center">
            <div className="spinner-ring absolute" />
            <img
              src="https://vcmthecelebritysource.com/wp-content/uploads/2024/10/Gcash-logo.jpg"
              alt="GCash logo"
              className="h-12 w-auto rounded-lg"
            />
          </div>
          <p className="text-sm text-navy-500 dark:text-white/60">
            Loading Re-KYM Compliance Platform…
          </p>
        </div>
      );
    }

    if (isError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center bg-white dark:bg-[var(--color-surface)]">
          <img
            src="https://vcmthecelebritysource.com/wp-content/uploads/2024/10/Gcash-logo.jpg"
            alt="GCash logo"
            className="mb-6 h-12 w-auto rounded-lg"
          />
          <div className="mx-auto max-w-md text-center">
            <p className="mb-2 text-lg font-semibold text-navy-900 dark:text-white">
              Unable to connect
            </p>
            <p className="mb-4 text-sm text-navy-500 dark:text-white/60">
              {error instanceof Error
                ? error.message
                : "Failed to load application configuration. Please try again."}
            </p>
            <button
              onClick={() => window.location.reload()}
              className="rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-primary-700"
            >
              Retry
            </button>
          </div>
        </div>
      );
    }

    const capabilities = new Set(data?.capabilities ?? []);

    const routeCapability: Record<string, string> = {
      "/partners": "route:partners:view",

      "/tracker": "route:tracker:view",
      "/configuration": "route:configuration:view",
      "/audit": "route:audit:view",
    };

    const canAccess = (path: string): boolean => {
      const required = routeCapability[path];
      if (!required) {
        return true;
      }
      return capabilities.has(required);
    };

    const gate = (path: string, element: JSX.Element): JSX.Element => {
      if (canAccess(path)) {
        return element;
      }
      return <Navigate to="/" replace />;
    };

    return (
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/partners" element={gate("/partners", <PartnersPage />)} />

          <Route path="/tracker" element={gate("/tracker", <TrackerPage />)} />
          <Route path="/configuration" element={gate("/configuration", <ConfigurationPage />)} />
          <Route path="/audit" element={gate("/audit", <AuditLogViewerPage />)} />
          <Route path="*" element={<DashboardPage />} />
        </Route>
      </Routes>
    );
  }

  function ProtectedApp() {
    if (IS_DEV_AUTH) {
      return (
        <DevAuthGuard>
          <AppRoutes />
        </DevAuthGuard>
      );
    }
    return <AppRoutes />;
  }

  const content = (
    <BrowserRouter>
      <Routes>
        {IS_DEV_AUTH && <Route path="/dev-login" element={<DevLoginPage />} />}
        <Route path="/*" element={<ProtectedApp />} />
      </Routes>
    </BrowserRouter>
  );

  if (IS_DEV_AUTH) {
    return (
      <QueryClientProvider client={queryClient}>
        <DevAuthProvider>{content}</DevAuthProvider>
      </QueryClientProvider>
    );
  }

  return <QueryClientProvider client={queryClient}>{content}</QueryClientProvider>;
}
