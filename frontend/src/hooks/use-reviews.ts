import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../services/api-client";

interface MakerReviewRequest {
  riskTags: string[];
  remarks: string;
}

interface CheckerDecisionRequest {
  decision: "approve" | "reject" | "reject_terminal";
  reason: string;
}

export function useSubmitMakerReview(caseId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: MakerReviewRequest) =>
      apiFetch(`/cases/${caseId}/maker-review`, {
        method: "POST",
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["case", caseId] });
      queryClient.invalidateQueries({ queryKey: ["cases"] });
    },
  });
}

export function useSubmitCheckerDecision(caseId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: CheckerDecisionRequest) =>
      apiFetch(`/cases/${caseId}/checker-decision`, {
        method: "POST",
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["case", caseId] });
      queryClient.invalidateQueries({ queryKey: ["cases"] });
    },
  });
}
