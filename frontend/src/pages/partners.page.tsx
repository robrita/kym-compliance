import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Button, Card, CardBody } from "../components";
import { SlideOver } from "../components/slide-over";
import { PartnersList } from "../features/partners/components/partners-list";
import { PartnerDetailPanel } from "../features/partners/components/partner-detail-panel";
import { PartnerConfirmationPanel } from "../features/partners/components/partner-confirmation-panel";
import {
  useAccountManagers,
  useEffectiveAccess,
  useNominatePartners,
  usePartnerWorkflowConfig,
} from "../hooks/use-partners";
import type { PartnerListItem } from "../types/partner";

function partnerKey(partner: Pick<PartnerListItem, "id" | "yearCreated">): string {
  return `${partner.id}:${partner.yearCreated}`;
}

export function PartnersPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [selected, setSelected] = useState<PartnerListItem | null>(null);
  const [confirmationTarget, setConfirmationTarget] = useState<{
    taskId: string;
    token?: string;
    title: string;
  } | null>(null);
  const [selectedMap, setSelectedMap] = useState<Record<string, PartnerListItem>>({});
  const [selectedManagerId, setSelectedManagerId] = useState("");
  const { data: effectiveAccess } = useEffectiveAccess();
  const capabilities = new Set(effectiveAccess?.capabilities ?? []);
  const canNominate = capabilities.has("partners:manage");
  const isInternalReviewer = capabilities.has("configuration:view");
  const { data: accountManagers } = useAccountManagers(true, canNominate);
  const { data: workflowConfig } = usePartnerWorkflowConfig();
  const isPageLocked = workflowConfig?.partnersPageLocked ?? false;
  const canEdit = canNominate && !isPageLocked;
  const nominateMutation = useNominatePartners();

  const selectedPartners = Object.values(selectedMap);

  function togglePartnerSelection(partner: PartnerListItem, checked: boolean) {
    const key = partnerKey(partner);
    setSelectedMap((prev) => {
      if (checked) {
        return { ...prev, [key]: partner };
      }
      const next = { ...prev };
      delete next[key];
      return next;
    });
  }

  function toggleVisibleSelection(partners: PartnerListItem[], checked: boolean) {
    setSelectedMap((prev) => {
      if (!checked) {
        const next = { ...prev };
        for (const partner of partners) {
          delete next[partnerKey(partner)];
        }
        return next;
      }
      const next = { ...prev };
      for (const partner of partners) {
        next[partnerKey(partner)] = partner;
      }
      return next;
    });
  }

  useEffect(() => {
    const mode = searchParams.get("mode");
    const taskId = searchParams.get("taskId");
    const token = searchParams.get("token");
    const partnerId = searchParams.get("partnerId");
    const yearCreated = searchParams.get("yearCreated");
    if (mode === "confirmation" && taskId && partnerId && yearCreated && !confirmationTarget) {
      setSelected(null);
      setConfirmationTarget({
        taskId,
        token: token ?? undefined,
        title: partnerId,
      });
    }
  }, [confirmationTarget, searchParams]);

  async function handleSendNomination() {
    if (selectedPartners.length === 0) {
      return;
    }
    if (!selectedManagerId) {
      return;
    }
    const payload = {
      partners: selectedPartners.map((partner) => ({
        partnerId: partner.id,
        yearCreated: partner.yearCreated,
      })),
      accountManagerId: selectedManagerId,
    };

    await nominateMutation.mutateAsync(payload);
    setSelectedMap({});
    setSelectedManagerId("");
  }

  const canSend = selectedPartners.length > 0 && Boolean(selectedManagerId);

  function handleOpenConfirmation(partner: PartnerListItem) {
    if (!partner.confirmationStatus || !partner.confirmationTaskId) {
      return;
    }
    setSelected(null);
    setConfirmationTarget({
      taskId: partner.confirmationTaskId,
      token: partner.confirmationToken ?? undefined,
      title: partner.name,
    });
    const next = new URLSearchParams(searchParams);
    next.set("mode", "confirmation");
    next.set("taskId", partner.confirmationTaskId);
    next.set("partnerId", partner.id);
    next.set("yearCreated", partner.yearCreated);
    if (partner.confirmationToken) {
      next.set("token", partner.confirmationToken);
    } else {
      next.delete("token");
    }
    setSearchParams(next);
  }

  function clearConfirmationTarget() {
    setConfirmationTarget(null);
    const next = new URLSearchParams(searchParams);
    next.delete("mode");
    next.delete("taskId");
    next.delete("partnerId");
    next.delete("yearCreated");
    next.delete("token");
    setSearchParams(next);
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="page-title">Partners</h2>
        <p className="page-subtitle">View partner profiles and documents</p>
      </div>

      {isPageLocked && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-800 dark:border-amber-700 dark:bg-amber-900/30 dark:text-amber-200">
          The partners page is currently locked for editing. Nominations and partner selection are
          disabled. Contact an admin or supervisor to unlock.
        </div>
      )}

      {canEdit && (
        <Card>
          <CardBody className="space-y-4">
            <div className="flex flex-wrap items-end gap-3">
              <div className="min-w-[220px] flex-1">
                <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                  Account Manager
                </label>
                <select
                  value={selectedManagerId}
                  onChange={(e) => setSelectedManagerId(e.target.value)}
                  className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
                >
                  <option value="">Select from directory</option>
                  {(accountManagers ?? []).map((manager) => (
                    <option key={manager.id} value={manager.id}>
                      {manager.name} ({manager.email})
                    </option>
                  ))}
                </select>
              </div>
              <Button
                onClick={handleSendNomination}
                loading={nominateMutation.isPending}
                disabled={!canSend}
              >
                Send nomination
              </Button>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-navy-600 dark:text-[var(--color-text-secondary)]">
              <span>
                Selected on current page: <strong>{selectedPartners.length}</strong>
              </span>
              <span>
                Default due days: {workflowConfig?.defaultDueDays ?? 7} | Nudge interval:{" "}
                {workflowConfig?.nudgeIntervalDays ?? 1} day(s)
              </span>
            </div>

            {nominateMutation.error && (
              <div className="alert-danger">{nominateMutation.error.message}</div>
            )}
            {nominateMutation.isSuccess && (
              <div className="alert-success">Nomination sent successfully.</div>
            )}
          </CardBody>
        </Card>
      )}

      <PartnersList
        onSelect={setSelected}
        selectedPartnerKeys={canEdit ? Object.keys(selectedMap) : undefined}
        onTogglePartnerSelection={canEdit ? togglePartnerSelection : undefined}
        onToggleVisibleSelection={canEdit ? toggleVisibleSelection : undefined}
        onOpenConfirmation={handleOpenConfirmation}
      />

      <SlideOver
        open={!!selected}
        onClose={() => setSelected(null)}
        title={selected?.name ?? "Partner Details"}
      >
        {selected && (
          <PartnerDetailPanel partnerId={selected.id} yearCreated={selected.yearCreated} />
        )}
      </SlideOver>

      <SlideOver
        open={!!confirmationTarget}
        onClose={clearConfirmationTarget}
        title={confirmationTarget?.title ?? "Partner Task"}
      >
        {confirmationTarget && (
          <PartnerConfirmationPanel
            taskId={confirmationTarget.taskId}
            token={confirmationTarget.token}
            isComplianceOfficer={isInternalReviewer}
          />
        )}
      </SlideOver>
    </div>
  );
}
