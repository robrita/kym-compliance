import { apiFetch } from "./api-client";
import type {
  AccountManagerEntry,
  DashboardStats,
  EffectiveAccess,
  Partner,
  PartnerNominationRequest,
  PartnerNominationResponse,
  PartnerTask,
  PartnerTaskFeedbackItem,
  RoleAccessMatrixResponse,
  TrackerCheckerFeedbackRequest,
  TrackerMakerDirectReviewRequest,
  TrackerMakerSendRequest,
  TrackerSendNoticeRequest,
  TrackerTask,
  PartnerWorkflowConfig,
  PaginatedPartnerList,
  PartnerSearchParams,
} from "../types/partner";

export function fetchDashboardStats(): Promise<DashboardStats> {
  return apiFetch<DashboardStats>("/partners/stats");
}

export function fetchPartners(
  params?: PartnerSearchParams,
  offset = 0,
  limit = 50,
): Promise<PaginatedPartnerList> {
  const searchParams = new URLSearchParams();
  if (params?.search) searchParams.set("search", params.search);
  if (params?.product) searchParams.set("product", params.product);
  if (params?.companyIndustry) searchParams.set("companyIndustry", params.companyIndustry);
  if (params?.businessAddressRegion)
    searchParams.set("businessAddressRegion", params.businessAddressRegion);
  if (params?.confirmationStatus) searchParams.set("confirmationStatus", params.confirmationStatus);
  if (params?.trackerStatus) searchParams.set("trackerStatus", params.trackerStatus);
  if (params?.trackerAttentionSeverity)
    searchParams.set("trackerAttentionSeverity", params.trackerAttentionSeverity);
  if (params?.yearCreated) searchParams.set("yearCreated", params.yearCreated);
  searchParams.set("offset", String(offset));
  searchParams.set("limit", String(limit));
  return apiFetch<PaginatedPartnerList>(`/partners?${searchParams.toString()}`);
}

export function fetchPartnerById(id: string, yearCreated: string): Promise<Partner> {
  return apiFetch<Partner>(`/partners/${id}?yearCreated=${encodeURIComponent(yearCreated)}`);
}

export function nominatePartners(
  body: PartnerNominationRequest,
): Promise<PartnerNominationResponse> {
  return apiFetch<PartnerNominationResponse>("/partners/workflow/nominate", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function fetchAccountManagers(activeOnly = false): Promise<AccountManagerEntry[]> {
  return apiFetch<AccountManagerEntry[]>(
    `/configuration/account-managers?activeOnly=${String(activeOnly)}`,
  );
}

export function fetchPartnerWorkflowConfig(): Promise<PartnerWorkflowConfig> {
  return apiFetch<PartnerWorkflowConfig>("/configuration/config");
}

export function updatePartnerWorkflowConfig(
  body: PartnerWorkflowConfig,
): Promise<PartnerWorkflowConfig> {
  return apiFetch<PartnerWorkflowConfig>("/configuration/config", {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export function setPartnersPageLock(locked: boolean): Promise<PartnerWorkflowConfig> {
  return apiFetch<PartnerWorkflowConfig>("/configuration/partners-page-lock", {
    method: "PUT",
    body: JSON.stringify({ locked }),
  });
}

export function fetchAccessMatrix(): Promise<RoleAccessMatrixResponse> {
  return apiFetch<RoleAccessMatrixResponse>("/configuration/access-matrix");
}

export function fetchMyEffectiveAccess(): Promise<EffectiveAccess> {
  return apiFetch<EffectiveAccess>("/configuration/access/me");
}

export function createAccountManager(
  body: Pick<AccountManagerEntry, "name" | "email" | "team" | "isActive">,
): Promise<AccountManagerEntry> {
  return apiFetch<AccountManagerEntry>("/configuration/account-managers", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function updateAccountManager(
  managerId: string,
  body: Partial<Pick<AccountManagerEntry, "name" | "email" | "team" | "isActive">>,
): Promise<AccountManagerEntry> {
  return apiFetch<AccountManagerEntry>(`/configuration/account-managers/${managerId}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export function deleteAccountManager(managerId: string): Promise<void> {
  return apiFetch<void>(`/configuration/account-managers/${managerId}`, {
    method: "DELETE",
  });
}

export function fetchPartnerTask(taskId: string, token?: string): Promise<PartnerTask> {
  const qs = token ? `?token=${encodeURIComponent(token)}` : "";
  return apiFetch<PartnerTask>(`/partners/workflow/tasks/${encodeURIComponent(taskId)}${qs}`);
}

export function submitPartnerTaskFeedback(
  taskId: string,
  token: string,
  feedbackItems: PartnerTaskFeedbackItem[],
): Promise<{ taskId: string; status: string; feedbackCount: number }> {
  return apiFetch<{ taskId: string; status: string; feedbackCount: number }>(
    `/partners/workflow/tasks/${encodeURIComponent(taskId)}/feedback`,
    {
      method: "POST",
      body: JSON.stringify({ token, feedbackItems }),
    },
  );
}

export function complianceReturnTask(
  taskId: string,
  token: string,
  partnerIds: string[],
  question: string,
): Promise<{ taskId: string; status: string; iterationCount: number }> {
  return apiFetch<{ taskId: string; status: string; iterationCount: number }>(
    `/partners/workflow/tasks/${encodeURIComponent(taskId)}/return`,
    {
      method: "POST",
      body: JSON.stringify({ token, partnerIds, question }),
    },
  );
}

export function complianceConfirmTask(
  taskId: string,
  token: string,
  partnerIds: string[],
): Promise<{ taskId: string; status: string; confirmedCount: number }> {
  return apiFetch<{ taskId: string; status: string; confirmedCount: number }>(
    `/partners/workflow/tasks/${encodeURIComponent(taskId)}/confirm`,
    {
      method: "POST",
      body: JSON.stringify({ token, partnerIds }),
    },
  );
}

export function resendTaskEmail(
  taskId: string,
): Promise<{ taskId: string; accountManagerEmail: string; resent: boolean }> {
  return apiFetch<{ taskId: string; accountManagerEmail: string; resent: boolean }>(
    `/partners/workflow/tasks/${encodeURIComponent(taskId)}/resend`,
    { method: "POST" },
  );
}

export function fetchLatestTrackerTask(
  partnerId: string,
  yearCreated: string,
): Promise<TrackerTask> {
  const searchParams = new URLSearchParams({ partnerId, yearCreated });
  return apiFetch<TrackerTask>(`/partners/tracker/tasks/latest?${searchParams.toString()}`);
}

export function sendTrackerReview(body: TrackerMakerSendRequest): Promise<TrackerTask> {
  return apiFetch<TrackerTask>("/partners/tracker/tasks/send-review", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function sendTrackerReviewDirect(
  body: TrackerMakerDirectReviewRequest,
): Promise<TrackerTask> {
  return apiFetch<TrackerTask>("/partners/tracker/tasks/send-review-direct", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function submitTrackerCheckerFeedback(
  taskId: string,
  body: TrackerCheckerFeedbackRequest,
): Promise<TrackerTask> {
  return apiFetch<TrackerTask>(
    `/partners/tracker/tasks/${encodeURIComponent(taskId)}/checker-feedback`,
    {
      method: "POST",
      body: JSON.stringify(body),
    },
  );
}

export function sendTrackerNotice(
  taskId: string | null,
  body: TrackerSendNoticeRequest,
): Promise<TrackerTask> {
  const path = taskId
    ? `/partners/tracker/tasks/${encodeURIComponent(taskId)}/send-notice`
    : "/partners/tracker/tasks/send-notice";
  return apiFetch<TrackerTask>(path, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function prepareUploadLink(
  partnerId: string,
  yearCreated: string,
): Promise<{ uploadId: string; uploadLink: string; uploadExpiresAt: string }> {
  const searchParams = new URLSearchParams({ partnerId, yearCreated });
  return apiFetch(`/partners/tracker/prepare-upload-link?${searchParams.toString()}`);
}
