import { useMemo, useState } from "react";
import { Button } from "../../../components";
import {
  useComplianceConfirm,
  useComplianceReturn,
  usePartnerTask,
  useResendTaskEmail,
  useSubmitPartnerTaskFeedback,
} from "../../../hooks/use-partners";

interface FeedbackDraft {
  pocName: string;
  pocEmail: string;
  feedbackType: "confirmed" | "corrected";
  comment: string;
  hasSubmitted?: boolean;
}

const STATUS_BADGES: Record<string, string> = {
  awaitingAccountManager: "badge-warning",
  feedbackSubmitted: "badge-primary",
  returnedForClarification: "badge-danger",
  confirmed: "badge-success",
};

const STATUS_LABELS: Record<string, string> = {
  awaitingAccountManager: "Awaiting Account Manager",
  feedbackSubmitted: "Feedback Submitted",
  returnedForClarification: "Returned for Clarification",
  confirmed: "Confirmed",
};

function statusBadgeClass(status: string): string {
  return STATUS_BADGES[status] ?? "badge-warning";
}

function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status;
}

interface PartnerConfirmationPanelProps {
  taskId: string;
  token?: string;
  isComplianceOfficer: boolean;
}

export function PartnerConfirmationPanel({
  taskId,
  token: tokenProp,
  isComplianceOfficer,
}: PartnerConfirmationPanelProps) {
  const { data: task, isLoading, error } = usePartnerTask(taskId, tokenProp);
  const effectiveToken = tokenProp || task?.token || "";
  const submitFeedback = useSubmitPartnerTaskFeedback(taskId);
  const complianceReturn = useComplianceReturn(taskId);
  const complianceConfirm = useComplianceConfirm(taskId);
  const resendEmail = useResendTaskEmail(taskId);

  const [drafts, setDrafts] = useState<Record<string, FeedbackDraft>>({});
  const [selectedPartnerIds, setSelectedPartnerIds] = useState<string[]>([]);
  const [question, setQuestion] = useState("");

  const initialDrafts = useMemo(() => {
    if (!task) return {} as Record<string, FeedbackDraft>;
    const map: Record<string, FeedbackDraft> = {};
    for (const partner of task.selectedPartners) {
      const existing = task.partnerFeedbacks.find((item) => item.partnerId === partner.partnerId);
      map[partner.partnerId] = {
        pocName: existing?.pocName ?? partner.pointOfContactName ?? "",
        pocEmail: existing?.pocEmail ?? partner.pointOfContactEmail ?? "",
        feedbackType: existing?.feedbackType ?? "confirmed",
        comment: existing?.comment ?? "",
        hasSubmitted: !!existing,
      };
    }
    return map;
  }, [task]);

  const currentDrafts = Object.keys(drafts).length > 0 ? drafts : initialDrafts;

  function updateDraft(partnerId: string, updates: Partial<FeedbackDraft>) {
    setDrafts((prev) => {
      const existing = prev[partnerId] ??
        currentDrafts[partnerId] ?? {
          pocName: "",
          pocEmail: "",
          feedbackType: "confirmed",
          comment: "",
          hasSubmitted: false,
        };
      return {
        ...prev,
        [partnerId]: { ...existing, ...updates },
      };
    });
  }

  async function handleSubmit() {
    const feedbackItems = task?.selectedPartners
      .map((partner) => {
        const draft = currentDrafts[partner.partnerId];
        if (!draft || !draft.pocName || !draft.pocEmail) {
          return null;
        }
        return {
          partnerId: partner.partnerId,
          pocName: draft.pocName,
          pocEmail: draft.pocEmail,
          feedbackType: draft.feedbackType,
          comment: draft.comment || undefined,
        };
      })
      .filter((item): item is NonNullable<typeof item> => item !== null);

    if (!effectiveToken || !feedbackItems || feedbackItems.length === 0) {
      return;
    }

    await submitFeedback.mutateAsync({ token: effectiveToken, feedbackItems });
  }

  function togglePartner(partnerId: string, checked: boolean) {
    setSelectedPartnerIds((prev) => {
      if (checked) {
        return prev.includes(partnerId) ? prev : [...prev, partnerId];
      }
      return prev.filter((item) => item !== partnerId);
    });
  }

  async function handleReturnToManager() {
    if (!effectiveToken || selectedPartnerIds.length === 0 || !question) {
      return;
    }
    await complianceReturn.mutateAsync({
      token: effectiveToken,
      partnerIds: selectedPartnerIds,
      question,
    });
    setQuestion("");
  }

  async function handleConfirmUpdates() {
    if (!effectiveToken || selectedPartnerIds.length === 0) {
      return;
    }
    await complianceConfirm.mutateAsync({ token: effectiveToken, partnerIds: selectedPartnerIds });
  }

  const officerReadOnly = task?.status === "awaitingAccountManager" || task?.status === "confirmed";
  const amReadOnly = task?.status === "feedbackSubmitted" || task?.status === "confirmed";

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="spinner" />
      </div>
    );
  }

  if (error) {
    return <div className="alert-danger">{error.message}</div>;
  }

  if (!task) {
    return <div className="alert-danger">Task not found.</div>;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-navy-900 dark:text-[var(--color-text)]">
            Assigned to {task.accountManagerName}
          </h3>
          <p className="text-xs text-navy-500 dark:text-[var(--color-text-tertiary)]">
            Due at: {new Date(task.dueAt).toLocaleString()}
          </p>
        </div>
        <span className={statusBadgeClass(task.status)}>{statusLabel(task.status)}</span>
      </div>

      {task.selectedPartners.map((partner) => {
        const draft = currentDrafts[partner.partnerId] ?? {
          pocName: "",
          pocEmail: "",
          feedbackType: "confirmed" as const,
          comment: "",
          hasSubmitted: false,
        };

        return (
          <div
            key={partner.partnerId}
            className="rounded-lg border border-navy-100 p-4 dark:border-[var(--color-border)]"
          >
            <p className="mb-3 text-sm font-semibold text-navy-900 dark:text-[var(--color-text)]">
              <label className="flex items-center gap-2">
                {isComplianceOfficer && !officerReadOnly && (
                  <input
                    type="checkbox"
                    checked={selectedPartnerIds.includes(partner.partnerId)}
                    onChange={(e) => togglePartner(partner.partnerId, e.target.checked)}
                  />
                )}
                {partner.name}
              </label>
            </p>
            {isComplianceOfficer ? (
              <div className="grid gap-3 text-sm text-navy-700 dark:text-[var(--color-text-secondary)] md:grid-cols-2">
                <div>
                  <span className="font-medium">POC Name:</span> {draft.pocName || "—"}
                </div>
                <div>
                  <span className="font-medium">POC Email:</span> {draft.pocEmail || "—"}
                </div>
                <div>
                  <span className="font-medium">Feedback:</span>{" "}
                  {draft.hasSubmitted
                    ? draft.feedbackType === "confirmed"
                      ? "Confirmed"
                      : "Corrected"
                    : "Pending"}
                </div>
                {draft.comment && (
                  <div>
                    <span className="font-medium">Comment:</span> {draft.comment}
                  </div>
                )}
              </div>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                <input
                  type="text"
                  placeholder="POC name"
                  value={draft.pocName}
                  disabled={amReadOnly}
                  onChange={(e) => updateDraft(partner.partnerId, { pocName: e.target.value })}
                  className="rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-60 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
                />
                <input
                  type="email"
                  placeholder="POC email"
                  value={draft.pocEmail}
                  disabled={amReadOnly}
                  onChange={(e) => updateDraft(partner.partnerId, { pocEmail: e.target.value })}
                  className="rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-60 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
                />
                <select
                  value={draft.feedbackType}
                  disabled={amReadOnly}
                  onChange={(e) =>
                    updateDraft(partner.partnerId, {
                      feedbackType: e.target.value as "confirmed" | "corrected",
                    })
                  }
                  className="rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-60 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
                >
                  <option value="confirmed">Confirmed</option>
                  <option value="corrected">Corrected</option>
                </select>
                <input
                  type="text"
                  placeholder="Comment (optional)"
                  value={draft.comment}
                  disabled={amReadOnly}
                  onChange={(e) => updateDraft(partner.partnerId, { comment: e.target.value })}
                  className="rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-60 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
                />
              </div>
            )}
          </div>
        );
      })}

      {!isComplianceOfficer && (
        <>
          {amReadOnly ? (
            <div className="alert-info">
              Feedback has been submitted. Waiting for compliance officer review.
            </div>
          ) : (
            <Button onClick={handleSubmit} loading={submitFeedback.isPending}>
              Submit feedback
            </Button>
          )}
          {submitFeedback.error && (
            <div className="alert-danger">{submitFeedback.error.message}</div>
          )}
          {submitFeedback.isSuccess && (
            <div className="alert-success">Feedback submitted successfully.</div>
          )}
        </>
      )}

      {isComplianceOfficer && (
        <div className="mt-4 space-y-3 rounded-lg border border-navy-100 p-4 dark:border-[var(--color-border)]">
          <h4 className="text-sm font-semibold text-navy-900 dark:text-[var(--color-text)]">
            Compliance Actions
          </h4>
          {officerReadOnly ? (
            <>
              <p className="text-xs text-navy-600 dark:text-[var(--color-text-secondary)]">
                {task.status === "awaitingAccountManager"
                  ? "Waiting for the account manager to submit feedback."
                  : "This task has been confirmed. No further actions available."}
              </p>
              {task.status === "awaitingAccountManager" && (
                <Button
                  variant="secondary"
                  onClick={() => resendEmail.mutate()}
                  loading={resendEmail.isPending}
                >
                  Resend email to AM
                </Button>
              )}
            </>
          ) : (
            <>
              <p className="text-xs text-navy-600 dark:text-[var(--color-text-secondary)]">
                Select partner rows above, then return for clarification or confirm and apply
                updates.
              </p>
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Question for account manager"
                className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
              />
              <div className="flex flex-wrap gap-2">
                <Button
                  onClick={handleConfirmUpdates}
                  loading={complianceConfirm.isPending}
                  disabled={selectedPartnerIds.length === 0}
                >
                  Update Partner
                </Button>
                <Button
                  variant="warning"
                  onClick={handleReturnToManager}
                  loading={complianceReturn.isPending}
                  disabled={selectedPartnerIds.length === 0 || !question}
                >
                  Return to AM
                </Button>
              </div>
            </>
          )}
          {resendEmail.isSuccess && (
            <div className="alert-success">Email resent to account manager.</div>
          )}
          {resendEmail.error && <div className="alert-danger">{resendEmail.error.message}</div>}
          {complianceReturn.error && (
            <div className="alert-danger">{complianceReturn.error.message}</div>
          )}
          {complianceConfirm.error && (
            <div className="alert-danger">{complianceConfirm.error.message}</div>
          )}
        </div>
      )}
    </div>
  );
}
