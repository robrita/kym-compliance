import { useCallback, useEffect, useRef, useState } from "react";
import { useAuditBrowse, useAuditFilterOptions } from "../../../hooks/use-audit";
import type { AuditBrowseParams } from "../../../hooks/use-audit";
import { Card, CardBody } from "../../../components";
import { actionColors } from "../../../theme/tokens";

const PAGE_SIZE = 50;

function getActionColor(action: string): string {
  for (const [key, color] of Object.entries(actionColors)) {
    if (action.startsWith(key)) return color;
  }
  return "bg-navy-100 text-navy-800 dark:bg-navy-800 dark:text-navy-200";
}

function formatAction(action: string): string {
  return action.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export function AuditLogViewerPage() {
  const [filters, setFilters] = useState<AuditBrowseParams>({
    yearCreated: new Date().getFullYear(),
  });
  const [nameInput, setNameInput] = useState("");
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  // Cursor stack: each entry is the continuation token for that page
  const [cursorStack, setCursorStack] = useState<(string | null)[]>([null]);
  const [pageIndex, setPageIndex] = useState(0);

  const currentToken = cursorStack[pageIndex] ?? null;
  const {
    data: browseData,
    isLoading: browseLoading,
    isFetching,
  } = useAuditBrowse(filters, currentToken, PAGE_SIZE);
  const { data: filterOptions } = useAuditFilterOptions();

  const items = browseData?.items ?? [];
  const hasNextPage = !!browseData?.continuationToken;

  const resetPagination = useCallback(() => {
    setCursorStack([null]);
    setPageIndex(0);
  }, []);

  function handleFilterChange(key: keyof AuditBrowseParams, value: string | number | undefined) {
    resetPagination();
    setFilters((prev) => ({ ...prev, [key]: value }));
  }

  function handleNameInputChange(value: string) {
    setNameInput(value);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      resetPagination();
      setFilters((prev) => ({
        ...prev,
        entityName: value.trim().length >= 2 ? value.trim() : undefined,
      }));
    }, 300);
  }

  useEffect(() => {
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, []);

  function handleNextPage() {
    if (!browseData?.continuationToken) return;
    const nextToken = browseData.continuationToken;
    setCursorStack((prev) => {
      const next = [...prev];
      // Store the next token at pageIndex + 1
      next[pageIndex + 1] = nextToken;
      return next;
    });
    setPageIndex((p) => p + 1);
  }

  function handlePrevPage() {
    if (pageIndex <= 0) return;
    setPageIndex((p) => p - 1);
  }

  return (
    <div className="page-container">
      <h1 className="page-title mb-6">Audit Log Viewer</h1>

      {/* Filter bar */}
      <Card className="mb-4">
        <CardBody>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-7">
            <div>
              <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                Entity Name
              </label>
              <input
                type="text"
                value={nameInput}
                onChange={(e) => handleNameInputChange(e.target.value)}
                placeholder="Search by name..."
                className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
              />
            </div>
            <FilterSelect
              label="Year"
              value={filters.yearCreated != null ? String(filters.yearCreated) : ""}
              onChange={(v) => handleFilterChange("yearCreated", v ? Number(v) : undefined)}
              options={(filterOptions?.yearsCreated ?? [new Date().getFullYear()]).map(String)}
            />
            <FilterSelect
              label="Entity Type"
              value={filters.entityType}
              onChange={(v) => handleFilterChange("entityType", v || undefined)}
              options={filterOptions?.entityTypes ?? ["partner", "tracker_task"]}
            />
            <FilterSelect
              label="Action"
              value={filters.action}
              onChange={(v) => handleFilterChange("action", v || undefined)}
              options={filterOptions?.actions ?? []}
            />
            <FilterSelect
              label="Actor Type"
              value={filters.actorType}
              onChange={(v) => handleFilterChange("actorType", v || undefined)}
              options={filterOptions?.actorTypes ?? ["user", "system_agent"]}
            />
            <div>
              <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                Date From
              </label>
              <input
                type="date"
                value={filters.dateFrom ?? ""}
                onChange={(e) => handleFilterChange("dateFrom", e.target.value)}
                className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                Date To
              </label>
              <input
                type="date"
                value={filters.dateTo ?? ""}
                onChange={(e) => handleFilterChange("dateTo", e.target.value)}
                className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
              />
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Results table */}
      <Card>
        <CardBody>
          {browseLoading && !isFetching && (
            <div className="flex items-center gap-2 text-navy-600 dark:text-[var(--color-text-secondary)]">
              <div className="spinner-sm border-primary-600 border-t-transparent" /> Loading audit
              events...
            </div>
          )}

          {!browseLoading && items.length === 0 && (
            <div className="text-navy-600 dark:text-[var(--color-text-secondary)]">
              No audit events found.
            </div>
          )}

          {items.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-navy-100 dark:border-[var(--color-border)]">
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      Date / Time
                    </th>
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      Entity Type
                    </th>
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      Entity Name
                    </th>
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      Entity ID
                    </th>
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      Action
                    </th>
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      Actor
                    </th>
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      State Change
                    </th>
                    <th className="px-4 py-3 text-xs font-semibold text-navy-500 dark:text-[var(--color-text-tertiary)]">
                      Reason
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((ev) => (
                    <tr
                      key={ev.auditEventId}
                      className="border-b border-navy-50 transition-colors hover:bg-navy-50/50 dark:border-[var(--color-border)] dark:hover:bg-[var(--color-surface-alt)]"
                    >
                      <td className="whitespace-nowrap px-4 py-3 text-navy-700 dark:text-[var(--color-text-secondary)]">
                        {new Date(ev.occurredAt).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                        {ev.entityType === "partner"
                          ? "Partner"
                          : ev.entityType === "tracker_task"
                            ? "Tracker Task"
                            : formatAction(ev.entityType)}
                      </td>
                      <td
                        className="max-w-[180px] truncate px-4 py-3 text-navy-700 dark:text-[var(--color-text-secondary)]"
                        title={ev.entityName ?? ""}
                      >
                        {ev.entityName || "\u2014"}
                      </td>
                      <td
                        className="px-4 py-3 font-mono text-xs text-navy-600 dark:text-[var(--color-text-tertiary)]"
                        title={ev.entityId}
                      >
                        {ev.entityId.slice(0, 8)}...
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${getActionColor(ev.action)}`}
                        >
                          {formatAction(ev.action)}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                        <span className="text-xs">{ev.actorId}</span>
                        <span className="ml-1 text-[10px] text-navy-400 dark:text-[var(--color-text-tertiary)]">
                          ({ev.actorType === "system_agent" ? "system" : "user"})
                        </span>
                      </td>
                      <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                        {ev.fromState && ev.toState ? `${ev.fromState} → ${ev.toState}` : "—"}
                      </td>
                      <td
                        className="max-w-[200px] truncate px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]"
                        title={ev.reason ?? ""}
                      >
                        {ev.reason || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {items.length > 0 && (
            <div className="mt-4 flex items-center justify-between border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
              <span className="text-xs text-navy-500 dark:text-[var(--color-text-tertiary)]">
                Page {pageIndex + 1}
                {isFetching ? " (loading…)" : ""}
              </span>
              <div className="flex items-center gap-2">
                <button
                  disabled={pageIndex <= 0}
                  onClick={handlePrevPage}
                  className="rounded-lg border border-navy-200 px-3 py-1.5 text-xs font-medium text-navy-700 transition-colors hover:bg-navy-50 disabled:cursor-not-allowed disabled:opacity-40 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)]"
                >
                  Previous
                </button>
                <span className="text-xs font-medium text-navy-700 dark:text-[var(--color-text-secondary)]">
                  Page {pageIndex + 1}
                </span>
                <button
                  disabled={!hasNextPage}
                  onClick={handleNextPage}
                  className="rounded-lg border border-navy-200 px-3 py-1.5 text-xs font-medium text-navy-700 transition-colors hover:bg-navy-50 disabled:cursor-not-allowed disabled:opacity-40 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)]"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  );
}

/* ---- Small inline filter select (matches partners-list pattern) ---- */

interface FilterSelectProps {
  label: string;
  value: string | undefined;
  onChange: (v: string) => void;
  options: string[];
}

function FilterSelect({ label, value, onChange, options }: FilterSelectProps) {
  return (
    <div>
      <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
        {label}
      </label>
      <select
        className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="">All</option>
        {options.map((o) => (
          <option key={o} value={o}>
            {formatAction(o)}
          </option>
        ))}
      </select>
    </div>
  );
}
