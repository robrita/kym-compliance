import { useState } from "react";
import { useUploadCheck, useTriggerUploadCheck } from "../../../hooks/use-upload-check";
import type { UploadCheck, ValidationFinding } from "../../../types/upload-check";

const verdictBadge: Record<string, string> = {
  consistent: "badge-success",
  inconsistent: "badge-danger",
};

function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("en-PH", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

/**
 * Self-contained validation report section for a partner.
 * Owns its own state and hooks — drop into any panel that has a partnerId.
 */
export function ValidationReportSection({ partnerId }: { partnerId: string }) {
  const [showReport, setShowReport] = useState(false);
  const [expandedFinding, setExpandedFinding] = useState<number | null>(null);

  const reportQuery = useUploadCheck(partnerId, showReport);
  const triggerMutation = useTriggerUploadCheck();

  const report: UploadCheck | undefined = reportQuery.data;
  const isNotFound = report?.status === "not_found";

  function handleGenerate() {
    triggerMutation.mutate([partnerId]);
    if (!showReport) setShowReport(true);
  }

  return (
    <section className="space-y-3 border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
          Document Validation Report
        </h3>
        {!showReport && (
          <button
            type="button"
            className="btn-tertiary text-xs"
            onClick={() => setShowReport(true)}
          >
            View Report
          </button>
        )}
      </div>

      {/* Loading state */}
      {showReport && reportQuery.isLoading && (
        <div className="flex items-center justify-center py-6">
          <div className="spinner" />
        </div>
      )}

      {/* Error state (real error, not 404) */}
      {showReport && reportQuery.isError && (
        <div className="alert-danger">
          Failed to load validation report: {reportQuery.error?.message ?? "Unknown error"}
        </div>
      )}

      {/* Not found — no report yet */}
      {showReport && isNotFound && (
        <div className="rounded-lg border border-navy-200 bg-white p-4 text-center dark:border-[var(--color-border)] dark:bg-[var(--color-surface-alt)]">
          <p className="text-sm text-navy-500 dark:text-[var(--color-text-tertiary)]">
            No document validation report available for this partner.
          </p>
          <button
            type="button"
            className="btn-primary mt-3"
            onClick={handleGenerate}
            disabled={triggerMutation.isPending}
          >
            {triggerMutation.isPending ? "Generating..." : "Generate Report"}
          </button>
        </div>
      )}

      {/* Partial — not enough docs */}
      {showReport && report?.status === "partial" && (
        <div className="alert-warning">
          <p>
            Fewer than 2 documents available for cross-validation ({report.documentCount} found).
            Upload more documents and regenerate.
          </p>
          <button
            type="button"
            className="btn-secondary mt-2 text-xs"
            onClick={handleGenerate}
            disabled={triggerMutation.isPending}
          >
            {triggerMutation.isPending ? "Generating..." : "Regenerate Report"}
          </button>
        </div>
      )}

      {/* Failed — LLM error */}
      {showReport && report?.status === "failed" && (
        <div className="alert-danger">
          <p>{report.errorMessage ?? "Validation failed. Please try again."}</p>
          <button
            type="button"
            className="btn-secondary mt-2 text-xs"
            onClick={handleGenerate}
            disabled={triggerMutation.isPending}
          >
            {triggerMutation.isPending ? "Regenerating..." : "Retry"}
          </button>
        </div>
      )}

      {/* Completed — full report */}
      {showReport && report?.status === "completed" && (
        <div className="space-y-3">
          {/* Verdict + Regenerate */}
          <div className="flex items-center justify-between">
            <span className={verdictBadge[report.overallVerdict ?? ""] ?? "badge-neutral"}>
              {report.overallVerdict === "consistent" ? "Consistent" : "Inconsistent"}
            </span>
            <button
              type="button"
              className="btn-tertiary text-xs"
              onClick={handleGenerate}
              disabled={triggerMutation.isPending}
            >
              {triggerMutation.isPending ? "Regenerating..." : "Regenerate"}
            </button>
          </div>

          {/* Summary */}
          {report.summary && (
            <p className="text-sm text-navy-700 dark:text-[var(--color-text-secondary)]">
              {report.summary}
            </p>
          )}

          {/* Findings */}
          {report.findings.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-xs font-semibold text-navy-400 dark:text-white/50">Findings</h4>
              {report.findings.map((finding, idx) => (
                <FindingCard
                  key={`${finding.category}-${idx}`}
                  finding={finding}
                  isExpanded={expandedFinding === idx}
                  onToggle={() => setExpandedFinding(expandedFinding === idx ? null : idx)}
                />
              ))}
            </div>
          )}

          {/* Detailed Analysis */}
          {report.detailedAnalysis && (
            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-navy-400 dark:text-white/50">Detailed Analysis</h4>
              <p className="whitespace-pre-wrap text-xs leading-relaxed text-navy-600 dark:text-[var(--color-text-secondary)]">
                {report.detailedAnalysis}
              </p>
            </div>
          )}

          {/* Documents analysed */}
          {report.documents.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-navy-400 dark:text-white/50">
                Documents Analysed ({report.documentCount})
              </h4>
              <ul className="space-y-1">
                {report.documents.map((doc) => (
                  <li
                    key={doc.fileMetadataId}
                    className="flex items-center justify-between rounded-md border border-navy-100 px-2 py-1 text-xs dark:border-[var(--color-border)]"
                  >
                    <span className="truncate text-navy-700 dark:text-[var(--color-text-secondary)]">{doc.fileName}</span>
                    <span className="ml-2 shrink-0 badge-neutral">{doc.docType ?? "unknown"}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Timestamps */}
          <div className="flex gap-4 text-[10px] text-navy-400 dark:text-white/40">
            <span>Created: {formatDateTime(report.createdAt)}</span>
            <span>Updated: {formatDateTime(report.updatedAt)}</span>
          </div>
        </div>
      )}

      {/* Trigger mutation error */}
      {triggerMutation.isError && (
        <div className="alert-danger mt-2">
          {triggerMutation.error?.message ?? "Failed to generate report."}
        </div>
      )}
    </section>
  );
}

function FindingCard({
  finding,
  isExpanded,
  onToggle,
}: {
  finding: ValidationFinding;
  isExpanded: boolean;
  onToggle: () => void;
}) {
  return (
    <div className="rounded-lg border border-navy-200 bg-white dark:border-[var(--color-border)] dark:bg-[var(--color-surface-alt)]">
      {/* Header — always visible */}
      <button
        type="button"
        className="flex w-full items-center justify-between px-3 py-2 text-left"
        onClick={onToggle}
      >
        <span className="text-xs font-medium text-navy-700 dark:text-[var(--color-text-secondary)]">
          {finding.category}
        </span>
        <div className="flex items-center gap-2">
          <span className={`text-[10px] ${verdictBadge[finding.verdict] ?? "badge-neutral"}`}>
            {finding.verdict}
          </span>
          <svg
            className={`h-3.5 w-3.5 text-navy-400 transition-transform dark:text-white/50 ${isExpanded ? "rotate-180" : ""}`}
            viewBox="0 0 20 20"
            fill="currentColor"
          >
            <path
              fillRule="evenodd"
              d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z"
              clipRule="evenodd"
            />
          </svg>
        </div>
      </button>

      {/* Expanded body */}
      {isExpanded && (
        <div className="border-t border-navy-100 px-3 py-2 dark:border-[var(--color-border)]">
          <p className="mb-2 text-xs text-navy-600 dark:text-[var(--color-text-secondary)]">
            {finding.explanation}
          </p>
          {finding.references.length > 0 && (
            <table className="w-full text-[10px]">
              <thead>
                <tr className="text-left text-navy-400 dark:text-white/50">
                  <th className="pb-1 pr-2 font-medium">File</th>
                  <th className="pb-1 pr-2 font-medium">Type</th>
                  <th className="pb-1 pr-2 font-medium">Field</th>
                  <th className="pb-1 font-medium">Value</th>
                </tr>
              </thead>
              <tbody>
                {finding.references.map((ref, i) => (
                  <tr key={i} className="text-navy-600 dark:text-[var(--color-text-secondary)]">
                    <td className="truncate pr-2 py-0.5">{ref.fileName}</td>
                    <td className="pr-2 py-0.5">{ref.docType ?? "—"}</td>
                    <td className="pr-2 py-0.5">{ref.entityKey}</td>
                    <td className="py-0.5">{ref.entityValue}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
