import { useState } from "react";
import { useAuditTrail } from "../../../hooks/use-audit";
import { WorkflowHistoryTimeline } from "../components/workflow-history-timeline";
import { Button } from "../../../components";

export function AuditLogViewerPage() {
  const [caseId, setCaseId] = useState("");
  const [searchId, setSearchId] = useState("");
  const { data: events, isLoading } = useAuditTrail(searchId || undefined);

  const handleSearch = () => {
    if (caseId.trim()) setSearchId(caseId.trim());
  };

  const handleExport = (format: "json" | "csv") => {
    if (!searchId) return;
    window.open(`/api/cases/${searchId}/audit-trail/export?format=${format}`);
  };

  return (
    <div className="page-container">
      <h1 className="page-title mb-6">Audit Log Viewer</h1>

      <div className="flex gap-2 mb-6">
        <input
          type="text"
          value={caseId}
          onChange={(e) => setCaseId(e.target.value)}
          className="flex-1 border rounded px-3 py-2 text-sm"
          placeholder="Enter Case ID..."
          onKeyDown={(e) => e.key === "Enter" && handleSearch()}
        />
        <Button onClick={handleSearch} size="md">
          Search
        </Button>
      </div>

      {searchId && (
        <div className="flex gap-2 mb-4">
          <button
            onClick={() => handleExport("json")}
            className="text-sm text-primary-600 hover:underline dark:text-primary-300"
          >
            Export JSON
          </button>
          <button
            onClick={() => handleExport("csv")}
            className="text-sm text-primary-600 hover:underline dark:text-primary-300"
          >
            Export CSV
          </button>
        </div>
      )}

      {isLoading && <div className="flex items-center gap-2 text-navy-600 dark:text-[var(--color-text-secondary)]"><div className="spinner-sm border-primary-600 border-t-transparent" /> Loading audit trail...</div>}

      {events && events.length === 0 && <div className="text-navy-600 dark:text-[var(--color-text-secondary)]">No audit events found.</div>}

      {events && events.length > 0 && <WorkflowHistoryTimeline events={events} />}
    </div>
  );
}
