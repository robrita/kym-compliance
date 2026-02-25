export type CaseState =
  | "Due"
  | "Notified"
  | "AwaitingSubmission"
  | "UnderMakerReview"
  | "PendingCheckerReview"
  | "NeedsCorrection"
  | "Approved"
  | "Rejected"
  | "Completed"
  | "Exception";

export type TriggerType = "schedule" | "data_change";
export type Priority = "normal" | "elevated" | "critical";
export type MerchantStatus = "active" | "suspended" | "closed";
export type RiskTier = "low" | "medium" | "high";
export type DecisionType = "approve" | "reject" | "reject_terminal";

export interface MerchantProfile {
  merchantId: string;
  legalName: string;
  contactEmail: string;
  status: MerchantStatus;
  riskTier: RiskTier;
  lastReKymCompletedAt?: string;
}

export interface ReviewSummary {
  makerUserId: string;
  riskTags: string[];
  remarksSummary: string;
  submittedForCheckAt: string;
}

export interface DecisionSummary {
  checkerUserId: string;
  decision: DecisionType;
  reason: string;
  decidedAt: string;
}

export interface ReKymCase {
  caseId: string;
  merchantId: string;
  currentState: CaseState;
  triggerType: TriggerType;
  ownerUserId: string;
  dueAt: string;
  priority: Priority;
  createdAt: string;
  completedAt?: string;
}

export interface ReKymCaseDetail extends ReKymCase {
  communicationStatus?: string;
  latestReview?: ReviewSummary;
  latestDecision?: DecisionSummary;
}

export interface AuditEvent {
  auditEventId: string;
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
