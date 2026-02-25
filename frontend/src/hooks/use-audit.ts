import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../services/api-client";
import type { AuditEvent } from "../types";

export function useAuditTrail(caseId: string | undefined) {
  return useQuery<AuditEvent[]>({
    queryKey: ["audit-trail", caseId],
    queryFn: () => apiFetch(`/cases/${caseId}/audit-trail`),
    enabled: !!caseId,
  });
}
