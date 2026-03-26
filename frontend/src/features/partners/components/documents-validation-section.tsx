import { useState, useRef, useCallback } from "react";
import { usePartnerDocuments } from "../../../hooks/use-upload-content";
import { useUploadCheck, useTriggerUploadCheck } from "../../../hooks/use-upload-check";
import { Card, CardBody } from "../../../components";
import type { PartnerDocument } from "../../../types/upload-content";
import type { UploadCheck, ValidationFinding } from "../../../types/upload-check";

/** Build a CSV string from a document's extracted fields and trigger download. */
function downloadFieldsAsCsv(doc: PartnerDocument) {
  const rows: string[][] = [["Field Name", "Value", "Confidence", "Type"]];
  for (const [name, field] of Object.entries(doc.fields)) {
    rows.push([
      name,
      field.value != null ? String(field.value) : "",
      field.confidence != null ? String(field.confidence) : "",
      field.type,
    ]);
  }

  const csvContent = rows
    .map((row) => row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(","))
    .join("\n");

  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const baseName = doc.originalFileName.replace(/\.[^.]+$/, "");
  const a = document.createElement("a");
  a.href = url;
  a.download = `${baseName}-fields.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

interface Props {
  partnerId: string;
}

/**
 * Unified Documents & Validation section.
 *
 * - Always-visible entity chips on each document card
 * - "Show Content" expand to reveal markdown
 * - Validation Report behind a collapse
 * - Cross-link from finding references scrolls to matching document card
 */
export function DocumentsValidationSection({ partnerId }: Props) {
  const docsQuery = usePartnerDocuments(partnerId);
  const documents = docsQuery.data?.documents ?? [];

  return (
    <div className="space-y-6">
      {/* Documents sub-section */}
      <DocumentCardList
        documents={documents}
        isLoading={docsQuery.isLoading}
        error={docsQuery.error}
      />

      {/* Validation Report sub-section */}
      <ValidationReportPanel partnerId={partnerId} documents={documents} />
    </div>
  );
}

/* ======================================================================== */
/* Document Card List                                                       */
/* ======================================================================== */

function DocumentCardList({
  documents,
  isLoading,
  error,
}: {
  documents: PartnerDocument[];
  isLoading: boolean;
  error: Error | null;
}) {
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());
  const cardRefs = useRef<Map<string, HTMLDivElement>>(new Map());

  const toggleExpand = useCallback((id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  const scrollToDoc = useCallback((fileMetadataId: string) => {
    // expand + scroll
    setExpandedIds((prev) => new Set(prev).add(fileMetadataId));
    setTimeout(() => {
      cardRefs.current.get(fileMetadataId)?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 50);
  }, []);

  if (isLoading) {
    return (
      <section>
        <SectionHeading>Extracted Documents</SectionHeading>
        <div className="flex items-center justify-center py-8">
          <div className="spinner" />
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section>
        <SectionHeading>Extracted Documents</SectionHeading>
        <div className="alert-danger">Failed to load documents: {error.message}</div>
      </section>
    );
  }

  if (documents.length === 0) {
    return (
      <section>
        <SectionHeading>Extracted Documents</SectionHeading>
        <Card>
          <CardBody>
            <div className="flex flex-col items-center gap-2 py-4">
              <EmptyDocIcon />
              <p className="text-sm text-navy-500 dark:text-[var(--color-text-tertiary)]">
                No extracted documents available for this partner yet.
              </p>
            </div>
          </CardBody>
        </Card>
      </section>
    );
  }

  return (
    <DocumentCardListContext.Provider value={{ scrollToDoc }}>
      <section>
        <SectionHeading>Extracted Documents ({documents.length})</SectionHeading>
        <div className="grid gap-3">
          {documents.map((doc) => (
            <DocumentCard
              key={doc.fileMetadataId}
              doc={doc}
              isExpanded={expandedIds.has(doc.fileMetadataId)}
              onToggle={() => toggleExpand(doc.fileMetadataId)}
              ref={(el) => {
                if (el) cardRefs.current.set(doc.fileMetadataId, el);
                else cardRefs.current.delete(doc.fileMetadataId);
              }}
            />
          ))}
        </div>
      </section>
    </DocumentCardListContext.Provider>
  );
}

/* Cross-link context so ValidationReportPanel can scroll to docs */
import { createContext, useContext, forwardRef } from "react";

const DocumentCardListContext = createContext<{
  scrollToDoc: (id: string) => void;
}>({ scrollToDoc: () => {} });

/* ======================================================================== */
/* Document Card                                                            */
/* ======================================================================== */

const DocumentCard = forwardRef<
  HTMLDivElement,
  {
    doc: PartnerDocument;
    isExpanded: boolean;
    onToggle: () => void;
  }
>(function DocumentCard({ doc, isExpanded, onToggle }, ref) {
  const canPreview = Boolean(doc.blobUrl);

  return (
    <div ref={ref}>
      <Card>
        <CardBody className="space-y-2">
          {/* Header row */}
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-navy-900 dark:text-white">
                {doc.originalFileName}
              </p>
              <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[10px]">
                {doc.fileType && <span className="badge-neutral">{doc.fileType}</span>}
                {doc.pageCount != null && (
                  <span className="text-navy-400 dark:text-white/40">
                    {doc.pageCount} page{doc.pageCount !== 1 ? "s" : ""}
                  </span>
                )}
              </div>
            </div>
            {Object.keys(doc.fields).length > 0 && (
              <button
                type="button"
                onClick={() => downloadFieldsAsCsv(doc)}
                className="shrink-0 text-xs font-medium text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300"
              >
                Download
              </button>
            )}
          </div>

          {/* Field chips — always visible */}
          {Object.keys(doc.fields).length > 0 && (
            <div className="flex flex-wrap gap-1">
              {Object.entries(doc.fields).map(([name, field]) => {
                const val = field.value;
                if (val == null || val === "" || (Array.isArray(val) && val.length === 0))
                  return null;
                return <FieldChip key={name} name={name} value={String(val)} />;
              })}
            </div>
          )}

          {/* Expand toggle */}
          {canPreview && (
            <button
              type="button"
              className="flex items-center gap-1 text-xs font-medium text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300"
              onClick={onToggle}
            >
              <ChevronIcon rotated={isExpanded} />
              {isExpanded ? "Hide Preview" : "Preview File"}
            </button>
          )}

          {/* Expanded preview — always use actual file, never markdown */}
          {isExpanded && canPreview && (
            <div className="border-t border-navy-100 pt-2 dark:border-[var(--color-border)]">
              <FilePreview
                blobUrl={doc.blobUrl!}
                contentType={doc.contentType}
                fileName={doc.originalFileName}
              />
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  );
});

function isImageFile(contentType: string, fileName: string): boolean {
  if (contentType.startsWith("image/")) return true;
  const ext = fileName.split(".").pop()?.toLowerCase() ?? "";
  return ["jpg", "jpeg", "png", "gif", "webp", "bmp", "svg"].includes(ext);
}

function FilePreview({
  blobUrl,
  contentType,
  fileName,
}: {
  blobUrl: string;
  contentType: string;
  fileName: string;
}) {
  const [fullscreen, setFullscreen] = useState(false);

  // Images get an <img> tag with fullscreen lightbox
  if (isImageFile(contentType, fileName)) {
    return (
      <>
        <button
          type="button"
          className="block w-full cursor-zoom-in"
          onClick={() => setFullscreen(true)}
        >
          <img
            src={blobUrl}
            alt={fileName}
            className="max-h-96 w-full rounded-md border border-navy-100 object-contain dark:border-[var(--color-border)]"
          />
        </button>
        {fullscreen && (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
            onClick={() => setFullscreen(false)}
            onKeyDown={(e) => {
              if (e.key === "Escape") setFullscreen(false);
            }}
            role="button"
            tabIndex={0}
          >
            <img
              src={blobUrl}
              alt={fileName}
              className="max-h-[90vh] max-w-[90vw] rounded-lg object-contain"
            />
            <button
              type="button"
              className="absolute right-4 top-4 rounded-full bg-white/20 p-2 text-white hover:bg-white/40"
              onClick={() => setFullscreen(false)}
              aria-label="Close preview"
            >
              <svg
                className="h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        )}
      </>
    );
  }

  // PDFs + everything else: embed via iframe (browser handles PDF natively,
  // other types get the browser's built-in viewer or download prompt)
  return (
    <iframe
      src={blobUrl}
      title={fileName}
      className="h-[500px] w-full rounded-md border border-navy-100 dark:border-[var(--color-border)]"
    />
  );
}

function FieldChip({ name, value }: { name: string; value: string }) {
  return (
    <span className="inline-flex items-baseline gap-1 rounded-full border border-navy-200 bg-navy-50 px-2 py-0.5 text-[10px] dark:border-[var(--color-border)] dark:bg-white/5">
      <span className="font-medium text-navy-500 dark:text-white/60">{name}</span>
      <span className="text-navy-800 dark:text-white/80">{value}</span>
    </span>
  );
}

/* ======================================================================== */
/* Validation Report Panel                                                  */
/* ======================================================================== */

const verdictBadge: Record<string, string> = {
  consistent: "badge-success",
  inconsistent: "badge-danger",
};

function ValidationReportPanel({
  partnerId,
  documents,
}: {
  partnerId: string;
  documents: PartnerDocument[];
}) {
  const [showReport, setShowReport] = useState(false);
  const [expandedFinding, setExpandedFinding] = useState<number | null>(null);

  const reportQuery = useUploadCheck(partnerId, showReport);
  const triggerMutation = useTriggerUploadCheck();

  const report: UploadCheck | undefined = reportQuery.data;
  const isNotFound = report?.status === "not_found";
  const { scrollToDoc } = useContext(DocumentCardListContext);

  function handleGenerate() {
    triggerMutation.mutate([partnerId]);
    if (!showReport) setShowReport(true);
  }

  // Find fileMetadataId from a finding reference fileName
  function findDocId(fileName: string): string | undefined {
    return documents.find((d) => d.originalFileName === fileName)?.fileMetadataId;
  }

  return (
    <section className="space-y-3 border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
      <div className="flex items-center justify-between">
        <SectionHeading noPad>Document Validation Report</SectionHeading>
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

      {showReport && reportQuery.isLoading && (
        <div className="flex items-center justify-center py-6">
          <div className="spinner" />
        </div>
      )}

      {showReport && reportQuery.isError && (
        <div className="alert-danger">
          Failed to load validation report: {reportQuery.error?.message ?? "Unknown error"}
        </div>
      )}

      {showReport && isNotFound && (
        <Card>
          <CardBody>
            <div className="text-center">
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
          </CardBody>
        </Card>
      )}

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

      {showReport && report?.status === "completed" && (
        <div className="space-y-3">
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

          {report.summary && (
            <p className="text-sm text-navy-700 dark:text-[var(--color-text-secondary)]">
              {report.summary}
            </p>
          )}

          {report.findings.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-xs font-semibold text-navy-400 dark:text-white/50">Findings</h4>
              {report.findings.map((finding, idx) => (
                <FindingCard
                  key={`${finding.category}-${idx}`}
                  finding={finding}
                  isExpanded={expandedFinding === idx}
                  onToggle={() => setExpandedFinding(expandedFinding === idx ? null : idx)}
                  onReferenceClick={(fileName) => {
                    const id = findDocId(fileName);
                    if (id) scrollToDoc(id);
                  }}
                />
              ))}
            </div>
          )}

          {report.detailedAnalysis && (
            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-navy-400 dark:text-white/50">
                Detailed Analysis
              </h4>
              <p className="whitespace-pre-wrap text-xs leading-relaxed text-navy-600 dark:text-[var(--color-text-secondary)]">
                {report.detailedAnalysis}
              </p>
            </div>
          )}

          {report.documents.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-navy-400 dark:text-white/50">
                Documents Analysed ({report.documentCount})
              </h4>
              <ul className="space-y-1">
                {report.documents.map((d) => (
                  <li
                    key={d.fileMetadataId}
                    className="flex items-center justify-between rounded-md border border-navy-100 px-2 py-1 text-xs dark:border-[var(--color-border)]"
                  >
                    <span className="truncate text-navy-700 dark:text-[var(--color-text-secondary)]">
                      {d.fileName}
                    </span>
                    <span className="ml-2 shrink-0 badge-neutral">
                      {d.fieldCount} field{d.fieldCount !== 1 ? "s" : ""}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex gap-4 text-[10px] text-navy-400 dark:text-white/40">
            <span>Created: {formatDateTime(report.createdAt)}</span>
            <span>Updated: {formatDateTime(report.updatedAt)}</span>
          </div>
        </div>
      )}

      {triggerMutation.isError && (
        <div className="alert-danger mt-2">
          {triggerMutation.error?.message ?? "Failed to generate report."}
        </div>
      )}
    </section>
  );
}

/* ======================================================================== */
/* Finding Card (with cross-link)                                           */
/* ======================================================================== */

function FindingCard({
  finding,
  isExpanded,
  onToggle,
  onReferenceClick,
}: {
  finding: ValidationFinding;
  isExpanded: boolean;
  onToggle: () => void;
  onReferenceClick: (fileName: string) => void;
}) {
  return (
    <div className="rounded-lg border border-navy-200 bg-white dark:border-[var(--color-border)] dark:bg-[var(--color-surface-alt)]">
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
          <ChevronIcon rotated={isExpanded} />
        </div>
      </button>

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
                  <th className="pb-1 pr-2 font-medium">Field</th>
                  <th className="pb-1 font-medium">Value</th>
                </tr>
              </thead>
              <tbody>
                {finding.references.map((ref, i) => (
                  <tr key={i} className="text-navy-600 dark:text-[var(--color-text-secondary)]">
                    <td className="truncate pr-2 py-0.5">
                      <button
                        type="button"
                        className="text-primary-600 hover:underline dark:text-primary-400"
                        onClick={() => onReferenceClick(ref.fileName)}
                      >
                        {ref.fileName}
                      </button>
                    </td>
                    <td className="pr-2 py-0.5">{ref.fieldName}</td>
                    <td className="py-0.5">{ref.fieldValue}</td>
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

/* ======================================================================== */
/* Shared helpers                                                           */
/* ======================================================================== */

function SectionHeading({ children, noPad }: { children: React.ReactNode; noPad?: boolean }) {
  return (
    <h3
      className={`text-sm font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50 ${noPad ? "" : "mb-3"}`}
    >
      {children}
    </h3>
  );
}

function ChevronIcon({ rotated }: { rotated: boolean }) {
  return (
    <svg
      className={`h-3.5 w-3.5 text-navy-400 transition-transform dark:text-white/50 ${rotated ? "rotate-180" : ""}`}
      viewBox="0 0 20 20"
      fill="currentColor"
    >
      <path
        fillRule="evenodd"
        d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function EmptyDocIcon() {
  return (
    <svg
      className="h-10 w-10 text-navy-300 dark:text-white/20"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={1.5}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z"
      />
    </svg>
  );
}

function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("en-PH", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}
