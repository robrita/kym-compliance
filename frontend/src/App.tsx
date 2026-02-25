import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AppShell } from "./components/app-shell";
import { DashboardPage } from "./pages/dashboard.page";
import { CasesPage } from "./pages/cases.page";
import { MakerTaskViewPage } from "./features/maker-dashboard/pages/maker-task-view.page";
import { CheckerApprovalViewPage } from "./features/checker-dashboard/pages/checker-approval-view.page";
import { DocumentSubmissionPage } from "./features/merchant-submission/pages/document-submission.page";
import { AuditLogViewerPage } from "./features/admin-dashboard/pages/audit-log-viewer.page";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/cases" element={<CasesPage />} />
            <Route path="/maker" element={<MakerTaskViewPage />} />
            <Route path="/checker" element={<CheckerApprovalViewPage />} />
            <Route path="/submissions" element={<DocumentSubmissionPage />} />
            <Route path="/audit" element={<AuditLogViewerPage />} />
            <Route path="*" element={<DashboardPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
