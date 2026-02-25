import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../services/api-client";
import type { ReKymCase, ReKymCaseDetail } from "../types";

export function useCases(params?: { state?: string; merchantId?: string }) {
  const searchParams = new URLSearchParams();
  if (params?.state) searchParams.set("state", params.state);
  if (params?.merchantId) searchParams.set("merchantId", params.merchantId);
  const query = searchParams.toString();

  return useQuery({
    queryKey: ["cases", params],
    queryFn: () => apiFetch<ReKymCase[]>(`/cases${query ? `?${query}` : ""}`),
  });
}

export function useCase(caseId: string | undefined) {
  return useQuery({
    queryKey: ["case", caseId],
    queryFn: () => apiFetch<ReKymCaseDetail>(`/cases/${caseId}`),
    enabled: !!caseId,
  });
}
