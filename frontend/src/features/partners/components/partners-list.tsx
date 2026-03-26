import { useState } from "react";
import { usePartners } from "../../../hooks/use-partners";
import { Card, CardBody } from "../../../components";
import type { PartnerListItem, PartnerSearchParams } from "../../../types/partner";

interface PartnersListProps {
  onSelect: (partner: PartnerListItem) => void;
  selectedPartnerKeys?: string[];
  onTogglePartnerSelection?: (partner: PartnerListItem, checked: boolean) => void;
  onToggleVisibleSelection?: (partners: PartnerListItem[], checked: boolean) => void;
  onOpenConfirmation?: (partner: PartnerListItem) => void;
}

const PAGE_SIZE = 50;

const confirmationStatusBadge: Record<string, string> = {
  awaitingAccountManager: "badge-warning",
  feedbackSubmitted: "badge-primary",
  returnedForClarification: "badge-danger",
  confirmed: "badge-success",
};

export function PartnersList({
  onSelect,
  selectedPartnerKeys,
  onTogglePartnerSelection,
  onToggleVisibleSelection,
  onOpenConfirmation,
}: PartnersListProps) {
  const [params, setParams] = useState<PartnerSearchParams>({});
  const [page, setPage] = useState(1);
  const offset = (page - 1) * PAGE_SIZE;
  const { data, isLoading, error } = usePartners(params, offset, PAGE_SIZE);

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const selectionEnabled = !!(
    selectedPartnerKeys &&
    onTogglePartnerSelection &&
    onToggleVisibleSelection
  );
  const selectableItems = items.filter(
    (item) => !item.confirmationLocked && !item.confirmationStatus,
  );
  const allVisibleSelected =
    selectionEnabled &&
    selectableItems.length > 0 &&
    selectableItems.every((item) => selectedPartnerKeys.includes(partnerKey(item)));

  function handleSearchChange(value: string) {
    setPage(1);
    setParams((prev) => ({ ...prev, search: value || undefined }));
  }

  function handleFilterChange(key: keyof PartnerSearchParams, value: string) {
    setPage(1);
    setParams((prev) => ({ ...prev, [key]: value || undefined }));
  }

  return (
    <div className="space-y-4">
      {/* Search + filters */}
      <div className="space-y-3">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <FilterSelect
            label="Product"
            value={params.product}
            onChange={(v) => handleFilterChange("product", v)}
            options={["EasyBiz Bundle", "EasyBiz Bundle + Funds Disbursement Booster"]}
          />
          <FilterSelect
            label="Industry"
            value={params.companyIndustry}
            onChange={(v) => handleFilterChange("companyIndustry", v)}
            options={["Food", "Convenience Store", "Healthcare", "Retail", "Transportation"]}
          />
          <FilterSelect
            label="Region"
            value={params.businessAddressRegion}
            onChange={(v) => handleFilterChange("businessAddressRegion", v)}
            options={[
              "National Capital Region (NCR)",
              "Region III (Central Luzon)",
              "Region IV-A (CALABARZON)",
              "Region VII (Central Visayas)",
            ]}
          />
          <FilterSelect
            label="Confirmation Status"
            value={params.confirmationStatus}
            onChange={(v) => handleFilterChange("confirmationStatus", v)}
            options={[
              "awaitingAccountManager",
              "feedbackSubmitted",
              "returnedForClarification",
              "confirmed",
            ]}
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
            Search
          </label>
          <input
            type="text"
            placeholder="Name, business name, or email"
            className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
            value={params.search ?? ""}
            onChange={(e) => handleSearchChange(e.target.value)}
          />
        </div>
      </div>

      {/* Table */}
      {isLoading && (
        <div className="flex items-center justify-center p-12">
          <div className="spinner" />
        </div>
      )}

      {error && <div className="alert-danger">Error loading partners: {error.message}</div>}

      {!isLoading && !error && (
        <Card>
          <CardBody>
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-navy-900 dark:text-[var(--color-text)]">
                Partner List
              </h3>
              <span className="text-sm text-navy-500 dark:text-[var(--color-text-tertiary)]">
                {total} partner{total !== 1 ? "s" : ""}
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm dark:text-[var(--color-text)]">
                <thead>
                  <tr className="border-b dark:border-[var(--color-border)]">
                    {selectionEnabled && (
                      <th className="table-header w-10">
                        <input
                          type="checkbox"
                          className="h-4 w-4 rounded border-navy-300 text-primary-600 focus:ring-primary-500"
                          checked={allVisibleSelected}
                          disabled={selectableItems.length === 0}
                          onChange={(e) =>
                            onToggleVisibleSelection!(selectableItems, e.target.checked)
                          }
                          aria-label="Select all visible partners"
                        />
                      </th>
                    )}
                    <th className="table-header">Name</th>
                    <th className="table-header">Business Name</th>
                    <th className="table-header">Product</th>
                    <th className="table-header">Industry</th>
                    <th className="table-header">Region</th>
                    <th className="table-header">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {items.length === 0 && (
                    <tr>
                      <td
                        colSpan={selectionEnabled ? 7 : 6}
                        className="px-4 py-8 text-center text-navy-400 dark:text-[var(--color-text-tertiary)]"
                      >
                        No partners found.
                      </td>
                    </tr>
                  )}
                  {items.map((p) => (
                    <tr
                      key={p.id}
                      className="table-row-hover border-b last:border-0 dark:border-[var(--color-border)]"
                      onClick={() => onSelect(p)}
                    >
                      {selectionEnabled && (
                        <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                          <input
                            type="checkbox"
                            className="h-4 w-4 rounded border-navy-300 text-primary-600 focus:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-40"
                            checked={selectedPartnerKeys!.includes(partnerKey(p))}
                            disabled={p.confirmationLocked || !!p.confirmationStatus}
                            onChange={(e) => onTogglePartnerSelection!(p, e.target.checked)}
                            aria-label={`Select ${p.name}`}
                          />
                        </td>
                      )}
                      <td className="px-4 py-3 font-medium text-primary-600 dark:text-primary-300">
                        {p.name}
                      </td>
                      <td className="px-4 py-3 text-navy-700 dark:text-[var(--color-text-secondary)]">
                        {p.businessRegisteredName}
                      </td>
                      <td className="px-4 py-3">
                        <span className="rounded-full bg-primary-50 px-2 py-0.5 text-xs font-medium text-primary-700 dark:bg-primary-900/40 dark:text-primary-200">
                          {p.product}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                        {p.companyIndustry}
                      </td>
                      <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                        {p.businessAddressRegion}
                      </td>
                      <td className="px-4 py-3">
                        {p.confirmationStatus ? (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              onOpenConfirmation?.(p);
                            }}
                            className={`rounded-md border px-2 py-1 text-xs font-semibold underline-offset-2 transition hover:underline focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                              confirmationStatusBadge[p.confirmationStatus] ?? "badge-neutral"
                            }`}
                          >
                            {p.confirmationStatus}
                          </button>
                        ) : (
                          <span className="badge-neutral">open</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {total > 0 && (
              <div className="mt-4 flex items-center justify-between border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
                <span className="text-xs text-navy-500 dark:text-[var(--color-text-tertiary)]">
                  Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    disabled={page <= 1}
                    onClick={() => setPage((p) => p - 1)}
                    className="rounded-lg border border-navy-200 px-3 py-1.5 text-xs font-medium text-navy-700 transition-colors hover:bg-navy-50 disabled:cursor-not-allowed disabled:opacity-40 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)]"
                  >
                    Previous
                  </button>
                  <span className="text-xs font-medium text-navy-700 dark:text-[var(--color-text-secondary)]">
                    Page {page} of {totalPages}
                  </span>
                  <button
                    disabled={page >= totalPages}
                    onClick={() => setPage((p) => p + 1)}
                    className="rounded-lg border border-navy-200 px-3 py-1.5 text-xs font-medium text-navy-700 transition-colors hover:bg-navy-50 disabled:cursor-not-allowed disabled:opacity-40 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)]"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </CardBody>
        </Card>
      )}
    </div>
  );
}

function partnerKey(partner: Pick<PartnerListItem, "id" | "yearCreated">): string {
  return `${partner.id}:${partner.yearCreated}`;
}

/* ---- Small inline filter select ---- */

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
            {o}
          </option>
        ))}
      </select>
    </div>
  );
}
