import { useQuery, keepPreviousData } from "@tanstack/react-query";
import { apiFetch } from "../services/api-client";
import type { AuditEvent, AuditBrowseResponse, AuditFilterOptions } from "../types";

export function useAuditTrail(entityId: string | undefined, entityType: string | undefined) {
  return useQuery<AuditEvent[]>({
    queryKey: ["audit-trail", entityId, entityType],
    queryFn: () =>
      apiFetch(
        `/audit-trail?entityId=${encodeURIComponent(entityId!)}&entityType=${encodeURIComponent(entityType!)}`,
      ),
    enabled: !!entityId && !!entityType,
  });
}

export interface AuditBrowseParams {
  yearCreated?: number;
  entityId?: string;
  entityType?: string;
  entityName?: string;
  action?: string;
  actorType?: string;
  dateFrom?: string;
  dateTo?: string;
}

export function useAuditBrowse(
  params: AuditBrowseParams,
  continuationToken: string | null = null,
  limit = 50,
) {
  return useQuery<AuditBrowseResponse>({
    queryKey: ["audit-browse", params, continuationToken, limit],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (params.yearCreated != null) qs.set("yearCreated", String(params.yearCreated));
      if (params.entityId) qs.set("entityId", params.entityId);
      if (params.entityType) qs.set("entityType", params.entityType);
      if (params.entityName) qs.set("entityName", params.entityName);
      if (params.action) qs.set("action", params.action);
      if (params.actorType) qs.set("actorType", params.actorType);
      if (params.dateFrom) qs.set("dateFrom", params.dateFrom);
      if (params.dateTo) qs.set("dateTo", params.dateTo);
      if (continuationToken) qs.set("continuationToken", continuationToken);
      qs.set("limit", String(limit));
      return apiFetch(`/audit-trail/browse?${qs.toString()}`);
    },
    staleTime: 30_000,
    placeholderData: keepPreviousData,
  });
}

export function useAuditFilterOptions() {
  return useQuery<AuditFilterOptions>({
    queryKey: ["audit-filter-options"],
    queryFn: () => apiFetch("/audit-trail/filter-options"),
    staleTime: 10 * 60 * 1000, // 10 minutes — options rarely change
  });
}
