import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  complianceConfirmTask,
  complianceReturnTask,
  createAccountManager,
  deleteAccountManager,
  fetchAccessMatrix,
  fetchAccountManagers,
  fetchDashboardStats,
  fetchMyEffectiveAccess,
  fetchPartnerById,
  fetchPartners,
  fetchPartnerTask,
  fetchPartnerWorkflowConfig,
  fetchLatestTrackerTask,
  nominatePartners,
  prepareUploadLink,
  resendTaskEmail,
  setPartnersPageLock,
  sendTrackerReview,
  sendTrackerReviewDirect,
  sendTrackerNotice,
  submitPartnerTaskFeedback,
  submitTrackerCheckerFeedback,
  updateAccountManager,
  updatePartnerWorkflowConfig,
} from "../services/partner.service";
import type {
  DashboardStats,
  EffectiveAccess,
  PartnerNominationRequest,
  PartnerSearchParams,
  PartnerTaskFeedbackItem,
  PartnerWorkflowConfig,
  TrackerCheckerFeedbackRequest,
  TrackerMakerDirectReviewRequest,
  TrackerMakerSendRequest,
  TrackerSendNoticeRequest,
} from "../types/partner";

export function useDashboardStats() {
  return useQuery<DashboardStats>({
    queryKey: ["dashboardStats"],
    queryFn: fetchDashboardStats,
  });
}

export function usePartners(params?: PartnerSearchParams, offset = 0, limit = 50) {
  return useQuery({
    queryKey: ["partners", params, offset, limit],
    queryFn: () => fetchPartners(params, offset, limit),
  });
}

export function usePartner(id: string | undefined, yearCreated: string | undefined) {
  return useQuery({
    queryKey: ["partner", id, yearCreated],
    queryFn: () => fetchPartnerById(id!, yearCreated!),
    enabled: !!id && !!yearCreated,
  });
}

export function useNominatePartners() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: PartnerNominationRequest) => nominatePartners(body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["partners"] });
    },
  });
}

export function useAccountManagers(activeOnly = true, enabled = true) {
  return useQuery({
    queryKey: ["accountManagers", activeOnly],
    queryFn: () => fetchAccountManagers(activeOnly),
    enabled,
  });
}

export function usePartnerWorkflowConfig(enabled = true) {
  return useQuery({
    queryKey: ["partnerWorkflowConfig"],
    queryFn: fetchPartnerWorkflowConfig,
    enabled,
  });
}

export function useUpdatePartnerWorkflowConfig() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: PartnerWorkflowConfig) => updatePartnerWorkflowConfig(body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["partnerWorkflowConfig"] });
    },
  });
}

export function useSetPartnersPageLock() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (locked: boolean) => setPartnersPageLock(locked),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["partnerWorkflowConfig"] });
    },
  });
}

export function useAccessMatrix(enabled = true) {
  return useQuery({
    queryKey: ["accessMatrix"],
    queryFn: fetchAccessMatrix,
    enabled,
  });
}

export function useEffectiveAccess(enabled = true) {
  return useQuery<EffectiveAccess>({
    queryKey: ["effectiveAccess"],
    queryFn: fetchMyEffectiveAccess,
    enabled,
    staleTime: 60_000,
  });
}

export function useCreateAccountManager() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createAccountManager,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["accountManagers"] });
    },
  });
}

export function useUpdateAccountManager() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ managerId, body }: { managerId: string; body: Record<string, unknown> }) =>
      updateAccountManager(managerId, body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["accountManagers"] });
    },
  });
}

export function useDeleteAccountManager() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (managerId: string) => deleteAccountManager(managerId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["accountManagers"] });
    },
  });
}

export function usePartnerTask(taskId: string | undefined, token?: string) {
  return useQuery({
    queryKey: ["partnerTask", taskId, token],
    queryFn: () => fetchPartnerTask(taskId!, token),
    enabled: Boolean(taskId),
  });
}

export function useSubmitPartnerTaskFeedback(taskId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      token,
      feedbackItems,
    }: {
      token: string;
      feedbackItems: PartnerTaskFeedbackItem[];
    }) => submitPartnerTaskFeedback(taskId, token, feedbackItems),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["partnerTask", taskId] });
      queryClient.invalidateQueries({ queryKey: ["partners"] });
    },
  });
}

export function useComplianceReturn(taskId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      token,
      partnerIds,
      question,
    }: {
      token: string;
      partnerIds: string[];
      question: string;
    }) => complianceReturnTask(taskId, token, partnerIds, question),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["partnerTask", taskId] });
      queryClient.invalidateQueries({ queryKey: ["partners"] });
    },
  });
}

export function useComplianceConfirm(taskId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ token, partnerIds }: { token: string; partnerIds: string[] }) =>
      complianceConfirmTask(taskId, token, partnerIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["partnerTask", taskId] });
      queryClient.invalidateQueries({ queryKey: ["partners"] });
    },
  });
}

export function useResendTaskEmail(taskId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => resendTaskEmail(taskId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["partnerTask", taskId] });
    },
  });
}

export function useLatestTrackerTask(
  partnerId: string | undefined,
  yearCreated: string | undefined,
  enabled = true,
) {
  return useQuery({
    queryKey: ["trackerTask", partnerId, yearCreated],
    queryFn: () => fetchLatestTrackerTask(partnerId!, yearCreated!),
    enabled: enabled && Boolean(partnerId && yearCreated),
    retry: false,
  });
}

export function useSendTrackerReview() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: TrackerMakerSendRequest) => sendTrackerReview(body),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ["partners"] });
      queryClient.invalidateQueries({
        queryKey: ["trackerTask", result.partnerId, result.yearCreated],
      });
    },
  });
}

export function useSendTrackerReviewDirect() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: TrackerMakerDirectReviewRequest) => sendTrackerReviewDirect(body),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ["partners"] });
      queryClient.invalidateQueries({
        queryKey: ["trackerTask", result.partnerId, result.yearCreated],
      });
    },
  });
}

export function useSubmitTrackerCheckerFeedback() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, body }: { taskId: string; body: TrackerCheckerFeedbackRequest }) =>
      submitTrackerCheckerFeedback(taskId, body),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ["partners"] });
      queryClient.invalidateQueries({
        queryKey: ["trackerTask", result.partnerId, result.yearCreated],
      });
    },
  });
}

export function useSendTrackerNotice() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, body }: { taskId: string | null; body: TrackerSendNoticeRequest }) =>
      sendTrackerNotice(taskId, body),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ["partners"] });
      queryClient.invalidateQueries({
        queryKey: ["trackerTask", result.partnerId, result.yearCreated],
      });
    },
  });
}

export function usePrepareUploadLink(
  partnerId: string | undefined,
  yearCreated: string | undefined,
  enabled = true,
) {
  return useQuery({
    queryKey: ["prepareUploadLink", partnerId, yearCreated],
    queryFn: () => prepareUploadLink(partnerId!, yearCreated!),
    enabled: enabled && Boolean(partnerId && yearCreated),
    staleTime: 5 * 60 * 1000,
  });
}
