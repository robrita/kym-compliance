export interface AuditEvent {
  auditEventId: string;
  entityId: string;
  entityType: string;
  entityName?: string;
  actorId: string;
  actorType: "user" | "system_agent";
  action: string;
  fromState?: string;
  toState?: string;
  reason?: string;
  metadata?: Record<string, unknown>;
  occurredAt: string;
  hash: string;
}

export interface AuditBrowseResponse {
  items: AuditEvent[];
  continuationToken: string | null;
  yearCreated: number;
  limit: number;
}

export interface AuditFilterOptions {
  entityTypes: string[];
  actions: string[];
  actorTypes: string[];
  yearsCreated: number[];
}

export type {
  DocumentAttachment,
  Partner,
  PartnerListItem,
  PartnerSearchParams,
} from "./partner";
