import { useMemo, useState } from "react";
import { Card, CardBody } from "../components";
import { SlideOver } from "../components/slide-over";
import { CopyIdBadge } from "../features/partners/components/partner-detail-panel";
import { PartnerDetailPanel } from "../features/partners/components/partner-detail-panel";
import {
  useEffectiveAccess,
  useLatestTrackerTask,
  usePartner,
  usePartners,
  usePrepareUploadLink,
  useSendTrackerNotice,
  useSendTrackerReview,
  useSendTrackerReviewDirect,
  useSubmitTrackerCheckerFeedback,
} from "../hooks/use-partners";
import type {
  PartnerListItem,
  PartnerSearchParams,
  TrackerAttentionSeverity,
  TrackerEmailThreadEntry,
} from "../types/partner";

const PAGE_SIZE = 50;

const trackerStatusBadge: Record<string, string> = {
  emailSent: "badge-info",
  emailReceived: "badge-info",
  pendingCheckerReview: "badge-warning",
  returnedForMaker: "badge-danger",
  approved: "badge-success",
};

const severityBadge: Record<string, string> = {
  critical: "badge-danger",
  high: "badge-warning",
  normal: "badge-neutral",
};

export function TrackerPage() {
  const { data: effectiveAccess } = useEffectiveAccess();
  const capabilities = new Set(effectiveAccess?.capabilities ?? []);
  const canSendReview = capabilities.has("tracker:send-review");
  const canCheckerAction = capabilities.has("tracker:checker-action");

  const [params, setParams] = useState<PartnerSearchParams>({});
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<PartnerListItem | null>(null);
  const [emailDraftPartner, setEmailDraftPartner] = useState<PartnerListItem | null>(null);
  const [emailThreadPartner, setEmailThreadPartner] = useState<PartnerListItem | null>(null);

  const offset = (page - 1) * PAGE_SIZE;
  const { data, isLoading, error } = usePartners(params, offset, PAGE_SIZE);

  const items = data?.items ?? [];

  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  function handleFilterChange(key: keyof PartnerSearchParams, value: string) {
    setPage(1);
    setParams((prev) => ({ ...prev, [key]: value || undefined }));
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="page-title">Tracker</h2>
        <p className="page-subtitle">Maker/checker tracking flow for partner validation</p>
      </div>

      <div className="space-y-4">
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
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
              label="Tracker Status"
              value={params.trackerStatus}
              onChange={(v) => handleFilterChange("trackerStatus", v)}
              options={[
                "emailSent",
                "emailReceived",
                "pendingCheckerReview",
                "returnedForMaker",
                "approved",
              ]}
            />
            <FilterSelect
              label="Severity"
              value={params.trackerAttentionSeverity}
              onChange={(v) => handleFilterChange("trackerAttentionSeverity", v)}
              options={["critical", "high", "normal"]}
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
              onChange={(e) => handleFilterChange("search", e.target.value)}
            />
          </div>
        </div>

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
                  {total} total partner{total !== 1 ? "s" : ""}
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm dark:text-[var(--color-text)]">
                  <thead>
                    <tr className="border-b dark:border-[var(--color-border)]">
                      <th className="table-header">Name</th>
                      <th className="table-header">Business Name</th>
                      <th className="table-header">Product</th>
                      <th className="table-header">Industry</th>
                      <th className="table-header">Region</th>
                      <th className="table-header">Tracker Status</th>
                      <th className="table-header">Severity</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.length === 0 && (
                      <tr>
                        <td
                          colSpan={7}
                          className="px-4 py-8 text-center text-navy-400 dark:text-[var(--color-text-tertiary)]"
                        >
                          No partners found.
                        </td>
                      </tr>
                    )}
                    {items.map((partner) => (
                      <tr
                        key={`${partner.id}:${partner.yearCreated}`}
                        className="table-row-hover border-b last:border-0 dark:border-[var(--color-border)] cursor-pointer"
                        onClick={() => setSelected(partner)}
                      >
                        <td className="px-4 py-3 font-medium text-primary-600 dark:text-primary-300">
                          {partner.name}
                        </td>
                        <td className="px-4 py-3 text-navy-700 dark:text-[var(--color-text-secondary)]">
                          {partner.businessRegisteredName}
                        </td>
                        <td className="px-4 py-3">
                          <span className="rounded-full bg-primary-50 px-2 py-0.5 text-xs font-medium text-primary-700 dark:bg-primary-900/40 dark:text-primary-200">
                            {partner.product}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                          {partner.companyIndustry}
                        </td>
                        <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                          {partner.businessAddressRegion}
                        </td>
                        <td className="px-4 py-3">
                          {(partner.trackerStatus === "emailSent" ||
                            partner.trackerStatus === "emailReceived" ||
                            partner.trackerStatus === "pendingCheckerReview" ||
                            partner.trackerStatus === "approved") &&
                          canSendReview ? (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                setEmailThreadPartner(partner);
                              }}
                              className={`rounded-md border px-2 py-1 text-xs font-semibold underline-offset-2 transition hover:underline focus:outline-none focus:ring-2 focus:ring-primary-500 ${trackerStatusBadge[partner.trackerStatus]}`}
                            >
                              {partner.trackerStatus}
                            </button>
                          ) : partner.trackerStatus === "returnedForMaker" && canSendReview ? (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelected(partner);
                              }}
                              className={`rounded-md border px-2 py-1 text-xs font-semibold underline-offset-2 transition hover:underline focus:outline-none focus:ring-2 focus:ring-primary-500 ${trackerStatusBadge.returnedForMaker}`}
                            >
                              returnedForMaker
                            </button>
                          ) : partner.trackerStatus ? (
                            <span
                              className={
                                trackerStatusBadge[partner.trackerStatus] ?? "badge-neutral"
                              }
                            >
                              {partner.trackerStatus}
                            </span>
                          ) : (
                            <span className="badge-neutral">open</span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {partner.trackerAttentionSeverity ? (
                            <span
                              className={
                                severityBadge[partner.trackerAttentionSeverity] ?? "badge-neutral"
                              }
                            >
                              {partner.trackerAttentionSeverity}
                            </span>
                          ) : (
                            <span className="text-xs text-navy-400 dark:text-[var(--color-text-tertiary)]">
                              —
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {total > 0 && (
                <div className="mt-4 flex items-center justify-between border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
                  <span className="text-xs text-navy-500 dark:text-[var(--color-text-tertiary)]">
                    Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      disabled={page <= 1}
                      onClick={() => setPage((currentPage) => currentPage - 1)}
                      className="rounded-lg border border-navy-200 px-3 py-1.5 text-xs font-medium text-navy-700 transition-colors hover:bg-navy-50 disabled:cursor-not-allowed disabled:opacity-40 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)]"
                    >
                      Previous
                    </button>
                    <span className="text-xs font-medium text-navy-700 dark:text-[var(--color-text-secondary)]">
                      Page {page} of {totalPages}
                    </span>
                    <button
                      disabled={page >= totalPages}
                      onClick={() => setPage((currentPage) => currentPage + 1)}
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

      <SlideOver
        open={!!selected}
        onClose={() => setSelected(null)}
        title={selected?.name ?? "Partner Details"}
      >
        {selected && (
          <TrackerDetailPanel
            partner={selected}
            canSendReview={canSendReview}
            canCheckerAction={canCheckerAction}
            onOpenEmailDraft={() => {
              setSelected(null);
              setEmailDraftPartner(selected);
            }}
            onOpenEmailThread={() => {
              setSelected(null);
              setEmailThreadPartner(selected);
            }}
          />
        )}
      </SlideOver>

      <SlideOver
        open={!!emailDraftPartner}
        onClose={() => setEmailDraftPartner(null)}
        title="Email Draft - Document Request"
      >
        {emailDraftPartner && (
          <TrackerEmailDraftPanel
            partner={emailDraftPartner}
            onSent={() => {
              setEmailDraftPartner(null);
              setEmailThreadPartner(emailDraftPartner);
            }}
          />
        )}
      </SlideOver>

      <SlideOver
        open={!!emailThreadPartner}
        onClose={() => setEmailThreadPartner(null)}
        title="Email Thread"
      >
        {emailThreadPartner && <TrackerEmailThreadPanel partner={emailThreadPartner} />}
      </SlideOver>
    </div>
  );
}

function TrackerDetailPanel({
  partner,
  canSendReview,
  canCheckerAction,
  onOpenEmailDraft,
  onOpenEmailThread,
}: {
  partner: PartnerListItem;
  canSendReview: boolean;
  canCheckerAction: boolean;
  onOpenEmailDraft: () => void;
  onOpenEmailThread: () => void;
}) {
  const latestTaskQuery = useLatestTrackerTask(partner.id, partner.yearCreated);
  const sendReviewMutation = useSendTrackerReview();
  const sendReviewDirectMutation = useSendTrackerReviewDirect();
  const checkerFeedbackMutation = useSubmitTrackerCheckerFeedback();

  const [attentionSeverity, setAttentionSeverity] = useState<TrackerAttentionSeverity>(
    partner.trackerAttentionSeverity ?? "normal",
  );
  const [secondaryTagsInput, setSecondaryTagsInput] = useState("");
  const [riskTagsInput, setRiskTagsInput] = useState("");
  const [documentValidationComment, setDocumentValidationComment] = useState("");

  const [checkerDecision, setCheckerDecision] = useState<"needsCorrection" | "approve">(
    "needsCorrection",
  );
  const [severityOverride, setSeverityOverride] = useState<"" | TrackerAttentionSeverity>("");
  const [feedbackComment, setFeedbackComment] = useState("");

  const latestTask = latestTaskQuery.data;
  const isPendingChecker = latestTask?.status === "pendingCheckerReview";

  async function handleSendReview() {
    if (!latestTask) return;
    const payload = {
      taskId: latestTask.taskId,
      attentionSeverity,
      secondaryTags: parseTagInput(secondaryTagsInput),
      riskTags: parseTagInput(riskTagsInput),
      documentValidationComment: documentValidationComment.trim(),
    };
    await sendReviewMutation.mutateAsync(payload);
    setDocumentValidationComment("");
    setRiskTagsInput("");
    setSecondaryTagsInput("");
  }

  async function handleSendReviewDirect() {
    const payload = {
      partnerId: partner.id,
      yearCreated: partner.yearCreated,
      attentionSeverity,
      secondaryTags: parseTagInput(secondaryTagsInput),
      riskTags: parseTagInput(riskTagsInput),
      documentValidationComment: documentValidationComment.trim(),
    };
    await sendReviewDirectMutation.mutateAsync(payload);
    setDocumentValidationComment("");
    setRiskTagsInput("");
    setSecondaryTagsInput("");
  }

  async function handleCheckerSubmit() {
    if (!latestTask) {
      return;
    }
    await checkerFeedbackMutation.mutateAsync({
      taskId: latestTask.taskId,
      body: {
        decision: checkerDecision,
        severityOverride: severityOverride || undefined,
        feedbackComment: feedbackComment.trim(),
      },
    });
    setFeedbackComment("");
    setSeverityOverride("");
  }

  return (
    <div className="space-y-6 text-sm">
      <PartnerDetailPanel partnerId={partner.id} yearCreated={partner.yearCreated} />

      <section className="space-y-2">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
          Latest Tracker Review
        </h3>
        {latestTaskQuery.isLoading && (
          <div className="text-xs text-navy-500 dark:text-[var(--color-text-tertiary)]">
            Loading latest review...
          </div>
        )}
        {latestTaskQuery.isError && (
          <div className="text-xs text-navy-500 dark:text-[var(--color-text-tertiary)]">
            No review history yet.
          </div>
        )}
        {latestTask && (
          <div className="space-y-2 rounded-lg border border-navy-200 bg-white p-3 dark:border-[var(--color-border)] dark:bg-[var(--color-surface-alt)]">
            <CopyIdBadge label="Task ID" value={latestTask.taskId} />
            <div className="flex flex-wrap gap-2">
              <span className={trackerStatusBadge[latestTask.status] ?? "badge-neutral"}>
                {latestTask.status}
              </span>
              <span className={severityBadge[latestTask.attentionSeverity] ?? "badge-neutral"}>
                {latestTask.attentionSeverity}
              </span>
            </div>
            <p className="text-navy-700 dark:text-[var(--color-text-secondary)]">
              {latestTask.documentValidationComment}
            </p>
            {latestTask.secondaryTags.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {latestTask.secondaryTags.map((tag) => (
                  <span key={tag} className="badge-neutral">
                    {tag}
                  </span>
                ))}
              </div>
            )}
            {latestTask.feedbackComment && (
              <div className="rounded-md border border-navy-200 px-2 py-1 text-xs text-navy-700 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)]">
                Checker feedback: {latestTask.feedbackComment}
              </div>
            )}
          </div>
        )}
      </section>

      {canSendReview && (
        <section className="space-y-3 border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
            Maker Actions
          </h3>

          {isPendingChecker && (
            <div className="alert-warning">This task is pending checker review.</div>
          )}
          {latestTask?.status === "approved" && (
            <div className="rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800 dark:border-green-800/40 dark:bg-green-900/20 dark:text-green-200">
              This task has been approved by the checker.
            </div>
          )}

          {/* Path A: Send email to partner (no task yet) */}
          {!latestTask && (
            <button type="button" className="btn-primary w-full" onClick={onOpenEmailDraft}>
              Send Email to Partner
            </button>
          )}

          {/* Email thread link — viewable regardless of status */}
          {latestTask &&
            latestTask.status !== "returnedForMaker" && (
              <button type="button" className="btn-primary w-full" onClick={onOpenEmailThread}>
                View Email Thread
              </button>
            )}

          {/* Returned for maker: offer both email and re-submit */}
          {latestTask?.status === "returnedForMaker" && (
            <div className="flex gap-3">
              <button type="button" className="btn-primary flex-1" onClick={onOpenEmailThread}>
                Send Email to Partner
              </button>
            </div>
          )}

          {/* Submit for Review form — shown when task has email thread OR is returned */}
          {latestTask && !isPendingChecker && latestTask.status !== "approved" && (
            <>
              <h4 className="pt-2 text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
                Submit for Checker Review
              </h4>

              <FilterSelect
                label="Attention Severity"
                value={attentionSeverity}
                onChange={(value) =>
                  setAttentionSeverity((value || "normal") as TrackerAttentionSeverity)
                }
                options={["critical", "high", "normal"]}
              />

              <div>
                <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                  Risk Profile Tags (comma-separated)
                </label>
                <input
                  type="text"
                  value={riskTagsInput}
                  onChange={(event) => setRiskTagsInput(event.target.value)}
                  placeholder="pep, high-volume-cash"
                  className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                  Secondary Tags (comma-separated)
                </label>
                <input
                  type="text"
                  value={secondaryTagsInput}
                  onChange={(event) => setSecondaryTagsInput(event.target.value)}
                  placeholder="docs-mismatch, poc-update"
                  className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                  Document Validation Comment
                </label>
                <textarea
                  rows={4}
                  value={documentValidationComment}
                  onChange={(event) => setDocumentValidationComment(event.target.value)}
                  placeholder="State evidence quality and exact issues for checker triage."
                  className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                />
              </div>

              {sendReviewMutation.error && (
                <div className="alert-danger">{sendReviewMutation.error.message}</div>
              )}

              <button
                type="button"
                className="btn-primary w-full"
                disabled={!documentValidationComment.trim() || sendReviewMutation.isPending}
                onClick={handleSendReview}
              >
                {sendReviewMutation.isPending ? "Submitting..." : "Submit for Checker Review"}
              </button>
            </>
          )}

          {/* Path B: Direct review (skip email — no existing task) */}
          {!latestTask && (
            <>
              <div className="flex items-center gap-2 pt-2">
                <div className="h-px flex-1 bg-navy-200 dark:bg-[var(--color-border)]" />
                <span className="text-xs text-navy-400 dark:text-[var(--color-text-tertiary)]">
                  or skip email
                </span>
                <div className="h-px flex-1 bg-navy-200 dark:bg-[var(--color-border)]" />
              </div>

              <FilterSelect
                label="Attention Severity"
                value={attentionSeverity}
                onChange={(value) =>
                  setAttentionSeverity((value || "normal") as TrackerAttentionSeverity)
                }
                options={["critical", "high", "normal"]}
              />

              <div>
                <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                  Risk Profile Tags (comma-separated)
                </label>
                <input
                  type="text"
                  value={riskTagsInput}
                  onChange={(event) => setRiskTagsInput(event.target.value)}
                  placeholder="pep, high-volume-cash"
                  className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                  Secondary Tags (comma-separated)
                </label>
                <input
                  type="text"
                  value={secondaryTagsInput}
                  onChange={(event) => setSecondaryTagsInput(event.target.value)}
                  placeholder="docs-mismatch, poc-update"
                  className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                  Document Validation Comment
                </label>
                <textarea
                  rows={4}
                  value={documentValidationComment}
                  onChange={(event) => setDocumentValidationComment(event.target.value)}
                  placeholder="State evidence quality and exact issues for checker triage."
                  className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                />
              </div>

              {sendReviewDirectMutation.error && (
                <div className="alert-danger">{sendReviewDirectMutation.error.message}</div>
              )}

              <button
                type="button"
                className="rounded-lg border border-navy-200 px-4 py-2 text-sm font-medium text-navy-700 transition-colors hover:bg-navy-50 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)] w-full"
                disabled={!documentValidationComment.trim() || sendReviewDirectMutation.isPending}
                onClick={handleSendReviewDirect}
              >
                {sendReviewDirectMutation.isPending
                  ? "Submitting..."
                  : "Submit Directly for Checker Review"}
              </button>
            </>
          )}
        </section>
      )}

      {canCheckerAction && latestTask?.status === "pendingCheckerReview" && (
        <section className="space-y-3 border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
            Checker Review
          </h3>

          <FilterSelect
            label="Decision"
            value={checkerDecision}
            onChange={(value) =>
              setCheckerDecision((value || "needsCorrection") as "needsCorrection" | "approve")
            }
            options={["needsCorrection", "approve"]}
          />

          <FilterSelect
            label="Severity Override"
            value={severityOverride}
            onChange={(value) =>
              setSeverityOverride((value || "") as "" | TrackerAttentionSeverity)
            }
            options={["critical", "high", "normal"]}
            includeBlank
          />

          <div>
            <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
              Feedback Comment
            </label>
            <textarea
              rows={4}
              value={feedbackComment}
              onChange={(event) => setFeedbackComment(event.target.value)}
              placeholder="Provide concise action-oriented feedback for maker."
              className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
            />
          </div>

          {checkerFeedbackMutation.error && (
            <div className="alert-danger">{checkerFeedbackMutation.error.message}</div>
          )}

          <button
            type="button"
            className="btn-primary w-full"
            disabled={!feedbackComment.trim() || checkerFeedbackMutation.isPending}
            onClick={handleCheckerSubmit}
          >
            {checkerFeedbackMutation.isPending ? "Submitting..." : "Submit Checker Feedback"}
          </button>
        </section>
      )}
    </div>
  );
}

function TrackerEmailDraftPanel({
  partner,
  onSent,
}: {
  partner: PartnerListItem;
  onSent?: () => void;
}) {
  const partnerDetail = usePartner(partner.id, partner.yearCreated);
  const uploadLinkQuery = usePrepareUploadLink(partner.id, partner.yearCreated);
  const sendNoticeMutation = useSendTrackerNotice();
  const [sent, setSent] = useState(false);

  const pocName = partnerDetail.data?.pointOfContactName ?? partner.name;
  const pocEmail = partnerDetail.data?.pointOfContactEmail ?? partner.businessEmailAddress ?? "";

  const uploadId = uploadLinkQuery.data?.uploadId ?? "";
  const uploadLink = uploadLinkQuery.data?.uploadLink ?? "";

  const defaultSubject = uploadId
    ? `[Action Required] KYM Compliance - Document Request for ${partner.businessRegisteredName ?? partner.name} | REF-${uploadId}`
    : `[Action Required] KYM Compliance - Document Request for ${partner.businessRegisteredName ?? partner.name}`;

  const defaultBody = useMemo(() => {
    const lines: string[] = [
      `Dear ${pocName},`,
      "",
      `We are writing regarding the KYM (Know Your Merchant) compliance review for "${partner.businessRegisteredName}". Please review and provide the required documents.`,
      "",
    ];
    if (uploadLink) {
      lines.push(`Upload Link: ${uploadLink}`);
      lines.push("");
    }
    lines.push(
      "Please update the required documents or details at your earliest convenience.",
      "",
      "If you have any questions, please contact our compliance team.",
      "",
      "Best regards,",
      "GCash KYM Compliance Team",
    );
    return lines.join("\n");
  }, [pocName, partner.businessRegisteredName, uploadLink]);

  const [subject, setSubject] = useState<string | null>(null);
  const [body, setBody] = useState<string | null>(null);

  const effectiveSubject = subject ?? defaultSubject;
  const effectiveBody = body ?? defaultBody;

  async function handleSend() {
    if (!pocEmail) return;
    await sendNoticeMutation.mutateAsync({
      taskId: null,
      body: {
        partnerId: partner.id,
        yearCreated: partner.yearCreated,
        toEmail: pocEmail,
        subject: effectiveSubject,
        body: effectiveBody,
      },
    });
    setSent(true);
    onSent?.();
  }

  const isLoading = partnerDetail.isLoading || uploadLinkQuery.isLoading;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="spinner" />
      </div>
    );
  }

  return (
    <div className="space-y-5 text-sm">
      <p className="text-navy-600 dark:text-[var(--color-text-secondary)]">
        Review and edit the email draft below, then send it to the partner to request document
        updates.
      </p>

      {sent && (
        <div className="rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800 dark:border-green-800/40 dark:bg-green-900/20 dark:text-green-200">
          Email sent successfully to {pocEmail}.
        </div>
      )}

      {/* Recipient */}
      <div>
        <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
          To
        </label>
        <div className="rounded-lg border border-navy-200 bg-navy-50 px-3 py-2 text-navy-900 dark:border-[var(--color-border)] dark:bg-[var(--color-surface-alt)] dark:text-white">
          {pocName} &lt;{pocEmail}&gt;
        </div>
      </div>

      {/* Subject */}
      <div>
        <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
          Subject
        </label>
        <input
          type="text"
          value={effectiveSubject}
          onChange={(e) => setSubject(e.target.value)}
          className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
        />
      </div>

      {/* Body */}
      <div>
        <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
          Body
        </label>
        <textarea
          rows={14}
          value={effectiveBody}
          onChange={(e) => setBody(e.target.value)}
          className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm leading-relaxed text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
        />
      </div>

      {sendNoticeMutation.error && (
        <div className="alert-danger">{sendNoticeMutation.error.message}</div>
      )}

      {/* Actions */}
      <div className="flex gap-3">
        <button
          type="button"
          className="btn-primary flex-1"
          disabled={
            !pocEmail ||
            !effectiveSubject.trim() ||
            !effectiveBody.trim() ||
            sendNoticeMutation.isPending ||
            sent
          }
          onClick={handleSend}
        >
          {sendNoticeMutation.isPending ? "Sending..." : sent ? "Sent" : "Send Email"}
        </button>
        <button
          type="button"
          className="flex-1 rounded-lg border border-navy-200 px-4 py-2 text-sm font-medium text-navy-700 transition-colors hover:bg-navy-50 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)]"
          onClick={() => {
            const mailtoUrl = `mailto:${encodeURIComponent(pocEmail)}?subject=${encodeURIComponent(effectiveSubject)}&body=${encodeURIComponent(effectiveBody)}`;
            window.open(mailtoUrl, "_blank");
          }}
        >
          Open in Email Client
        </button>
      </div>
    </div>
  );
}

function TrackerEmailThreadPanel({ partner }: { partner: PartnerListItem }) {
  const latestTaskQuery = useLatestTrackerTask(partner.id, partner.yearCreated);
  const sendNoticeMutation = useSendTrackerNotice();
  const partnerDetail = usePartner(partner.id, partner.yearCreated);

  const [replySubject, setReplySubject] = useState("");
  const [replyBody, setReplyBody] = useState("");
  const [showReplyForm, setShowReplyForm] = useState(false);

  const task = latestTaskQuery.data;
  const pocEmail = partnerDetail.data?.pointOfContactEmail ?? partner.businessEmailAddress ?? "";
  const thread: TrackerEmailThreadEntry[] = task?.emailThread ?? [];

  const [expandedIndex, setExpandedIndex] = useState<number | null>(null);

  async function handleSendReply() {
    if (!task || !pocEmail || !replySubject.trim() || !replyBody.trim()) return;
    await sendNoticeMutation.mutateAsync({
      taskId: task.taskId,
      body: {
        partnerId: partner.id,
        yearCreated: partner.yearCreated,
        toEmail: pocEmail,
        subject: replySubject,
        body: replyBody,
      },
    });
    setReplySubject("");
    setReplyBody("");
    setShowReplyForm(false);
  }

  if (latestTaskQuery.isLoading || partnerDetail.isLoading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="spinner" />
      </div>
    );
  }

  return (
    <div className="space-y-5 text-sm">
      <p className="text-navy-600 dark:text-[var(--color-text-secondary)]">
        Email thread for{" "}
        <span className="font-semibold">{partner.businessRegisteredName ?? partner.name}</span>
      </p>

      {/* Reply button / form */}
      {task &&
        (task.status === "emailSent" ||
          task.status === "emailReceived" ||
          task.status === "returnedForMaker") && (
          <div className="border-b border-navy-100 pb-4 dark:border-[var(--color-border)]">
            {!showReplyForm ? (
              <button
                type="button"
                className="btn-primary w-full"
                onClick={() => {
                  const lastEntry = thread[thread.length - 1];
                  setReplySubject(
                    lastEntry ? `Re: ${lastEntry.subject.replace(/^Re:\s*/i, "")}` : "",
                  );
                  setShowReplyForm(true);
                }}
              >
                Send Reply
              </button>
            ) : (
              <div className="space-y-3">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
                  Send Reply
                </h4>
                <div>
                  <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                    Subject
                  </label>
                  <input
                    type="text"
                    value={replySubject}
                    onChange={(e) => setReplySubject(e.target.value)}
                    className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                    Body
                  </label>
                  <textarea
                    rows={6}
                    value={replyBody}
                    onChange={(e) => setReplyBody(e.target.value)}
                    placeholder="Write your reply..."
                    className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm leading-relaxed text-navy-900 placeholder:text-navy-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white dark:placeholder:text-white/40"
                  />
                </div>

                {sendNoticeMutation.error && (
                  <div className="alert-danger">{sendNoticeMutation.error.message}</div>
                )}

                <div className="flex gap-3">
                  <button
                    type="button"
                    className="btn-primary flex-1"
                    disabled={
                      !replySubject.trim() || !replyBody.trim() || sendNoticeMutation.isPending
                    }
                    onClick={handleSendReply}
                  >
                    {sendNoticeMutation.isPending ? "Sending..." : "Send Email"}
                  </button>
                  <button
                    type="button"
                    className="flex-1 rounded-lg border border-navy-200 px-4 py-2 text-sm font-medium text-navy-700 transition-colors hover:bg-navy-50 dark:border-[var(--color-border)] dark:text-[var(--color-text-secondary)] dark:hover:bg-[var(--color-surface-alt)]"
                    onClick={() => setShowReplyForm(false)}
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

      {thread.length === 0 && (
        <div className="rounded-lg border border-navy-200 bg-navy-50 px-4 py-6 text-center text-sm text-navy-500 dark:border-[var(--color-border)] dark:bg-[var(--color-surface-alt)] dark:text-[var(--color-text-tertiary)]">
          No emails in this thread yet.
        </div>
      )}

      {thread.length > 0 && (
        <div className="relative">
          {/* Vertical timeline line */}
          <div className="absolute left-1/2 top-0 h-full w-px -translate-x-1/2 bg-navy-200 dark:bg-[var(--color-border)]" />

          <div className="space-y-4">
            {[...thread].reverse().map((entry, idx) => {
              const isSent = entry.direction === "sent";
              const isExpanded = expandedIndex === idx;
              const dateStr = new Date(entry.timestamp).toLocaleString();

              return (
                <div
                  key={idx}
                  className={`relative flex ${isSent ? "justify-end" : "justify-start"}`}
                >
                  {/* Dot on the timeline */}
                  <div
                    className={`absolute left-1/2 top-3 z-10 h-3 w-3 -translate-x-1/2 rounded-full border-2 border-white dark:border-[var(--color-surface)] ${
                      isSent ? "bg-primary-500" : "bg-sky-500"
                    }`}
                  />

                  <div className={`w-[45%] ${isSent ? "pr-0 pl-0" : "pl-0 pr-0"}`}>
                    <button
                      type="button"
                      onClick={() => setExpandedIndex(isExpanded ? null : idx)}
                      className={`w-full rounded-lg border px-3 py-2 text-left transition-colors hover:shadow-sm focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                        isSent
                          ? "border-primary-200 bg-primary-50 dark:border-primary-800/40 dark:bg-primary-900/20"
                          : "border-sky-200 bg-sky-50 dark:border-sky-800/40 dark:bg-sky-900/20"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span
                          className={`text-xs font-semibold ${isSent ? "text-primary-700 dark:text-primary-300" : "text-sky-700 dark:text-sky-300"}`}
                        >
                          {isSent ? "Email Sent" : "Email Received"}
                        </span>
                        <span className="text-[10px] text-navy-400 dark:text-[var(--color-text-tertiary)]">
                          {dateStr}
                        </span>
                      </div>
                      <div className="mt-1 truncate text-xs text-navy-600 dark:text-[var(--color-text-secondary)]">
                        {entry.subject}
                      </div>
                    </button>

                    {isExpanded && (
                      <div
                        className={`mt-1 rounded-lg border px-3 py-3 text-xs ${
                          isSent
                            ? "border-primary-200 bg-white dark:border-primary-800/40 dark:bg-[var(--color-surface-alt)]"
                            : "border-sky-200 bg-white dark:border-sky-800/40 dark:bg-[var(--color-surface-alt)]"
                        }`}
                      >
                        <div className="mb-2 space-y-1 text-navy-500 dark:text-[var(--color-text-tertiary)]">
                          <div>
                            <span className="font-medium">From:</span> {entry.fromEmail}
                          </div>
                          <div>
                            <span className="font-medium">To:</span> {entry.toEmail}
                          </div>
                          <div>
                            <span className="font-medium">Subject:</span> {entry.subject}
                          </div>
                        </div>
                        <div className="whitespace-pre-wrap text-navy-700 dark:text-[var(--color-text-secondary)]">
                          {entry.body}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Task reference */}
      {task && (
        <div className="border-t border-navy-100 pt-4 dark:border-[var(--color-border)]">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
            Reference
          </h4>
          <div className="space-y-1 text-xs text-navy-600 dark:text-[var(--color-text-tertiary)]">
            <CopyIdBadge label="Task ID" value={task.taskId} />
            <div className="flex flex-wrap gap-2">
              <span className={trackerStatusBadge[task.status] ?? "badge-neutral"}>
                {task.status}
              </span>
              <span className={severityBadge[task.attentionSeverity] ?? "badge-neutral"}>
                {task.attentionSeverity}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

interface FilterSelectProps {
  label: string;
  value: string | undefined;
  onChange: (value: string) => void;
  options: string[];
  includeBlank?: boolean;
}

function FilterSelect({
  label,
  value,
  onChange,
  options,
  includeBlank = false,
}: FilterSelectProps) {
  return (
    <div className="min-w-[160px]">
      <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
        {label}
      </label>
      <select
        className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
        value={value ?? ""}
        onChange={(event) => onChange(event.target.value)}
      >
        <option value="">{includeBlank ? "No override" : "All"}</option>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </div>
  );
}

function parseTagInput(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter((item) => item.length > 0);
}
