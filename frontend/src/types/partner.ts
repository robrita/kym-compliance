export interface DocumentAttachment {
  documentLink: string;
  parsedContent: string;
}

export interface Partner {
  id: string;
  yearCreated: string;
  product: string;
  name: string;
  mobileNumber: string;
  businessRegisteredName: string;
  monthlyIncomeRange: string;
  businessEmailAddress: string;
  businessStructure: string;
  companyIndustry: string;
  industrySubcategory: string;
  numberOfEmployees: string;
  businessAddressRegion: string;
  businessAddressProvince: string;
  businessAddressCity: string;
  businessRegistrationDtiOrSec: DocumentAttachment;
  birRegistrationForm2303: DocumentAttachment;
  validIdWithSpecimenSignature: DocumentAttachment;
  proofOfBankAccount: DocumentAttachment;
  pointOfContactName?: string;
  pointOfContactEmail?: string;
  confirmationStatus?:
    | "awaitingAccountManager"
    | "feedbackSubmitted"
    | "returnedForClarification"
    | "confirmed";
  confirmationLocked?: boolean;
  confirmationTaskId?: string;
  confirmationToken?: string;
  confirmationManagerName?: string;
  confirmationManagerEmail?: string;
  confirmationDueAt?: string;
  confirmationQuestionHistory?: Array<{ question: string; partnerIds: string[]; askedAt: string; askedBy: string }>;
  createdAt: string;
  updatedAt: string;
}

export interface PartnerListItem {
  id: string;
  yearCreated: string;
  product: string;
  name: string;
  mobileNumber: string;
  businessRegisteredName: string;
  businessEmailAddress: string;
  companyIndustry: string;
  businessAddressRegion: string;
  confirmationStatus?:
    | "awaitingAccountManager"
    | "feedbackSubmitted"
    | "returnedForClarification"
    | "confirmed";
  confirmationLocked?: boolean;
  confirmationTaskId?: string;
  confirmationToken?: string;
  confirmationManagerName?: string;
  confirmationDueAt?: string;
  trackerStatus?: "pendingCheckerReview" | "returnedForMaker" | "reviewed" | "emailSent" | "emailReceived";
  trackerAttentionSeverity?: "critical" | "high" | "normal";
  trackerSecondaryTags?: string[];
  trackerPendingChecker?: boolean;
  trackerUpdatedAt?: string;
}

export interface PartnerSearchParams {
  search?: string;
  product?: string;
  companyIndustry?: string;
  businessAddressRegion?: string;
  confirmationStatus?: string;
  trackerStatus?: string;
  trackerAttentionSeverity?: string;
  yearCreated?: string;
}

export interface PaginatedPartnerList {
  items: PartnerListItem[];
  total: number;
  offset: number;
  limit: number;
}

export interface DashboardStats {
  total: number;
  open: number;
  awaitingAccountManager: number;
  feedbackSubmitted: number;
  returnedForClarification: number;
  confirmed: number;
  trackerOpen: number;
  trackerPendingReview: number;
  trackerReturnedForMaker: number;
  trackerReviewed: number;
}

export interface PartnerSelection {
  partnerId: string;
  yearCreated: string;
}

export interface PartnerNominationRequest {
  partners: PartnerSelection[];
  accountManagerId: string;
}

export interface PartnerNominationResponse {
  selectedCount: number;
  dueAt: string;
  accountManagerEmail: string;
  taskIds: string[];
}

export interface AccountManagerEntry {
  id: string;
  name: string;
  email: string;
  team: string;
  isActive: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface PartnerWorkflowConfig {
  complianceDistributionList: string[];
  defaultDueDays: number;
  nudgeIntervalDays: number;
  partnersPageLocked: boolean;
}

export interface RoleAccessRule {
  role: string;
  capabilities: string[];
}

export interface RoleAccessMatrixPayload {
  roles: RoleAccessRule[];
}

export interface RoleAccessMatrixResponse {
  payload: RoleAccessMatrixPayload;
}

export interface EffectiveAccess {
  userId: string;
  roles: string[];
  capabilities: string[];
}

export interface PartnerTaskFeedbackItem {
  partnerId: string;
  pocName: string;
  pocEmail: string;
  feedbackType: "confirmed" | "corrected";
  comment?: string;
}

export interface PartnerTask {
  taskId: string;
  status: string;
  dueAt: string;
  token: string | null;
  accountManagerName: string;
  accountManagerEmail: string;
  selectedPartners: Array<{
    partnerId: string;
    yearCreated: string;
    name: string;
    pointOfContactName?: string;
    pointOfContactEmail?: string;
  }>;
  partnerFeedbacks: PartnerTaskFeedbackItem[];
  questionHistory: Array<{ question: string; partnerIds: string[]; askedAt: string; askedBy: string }>;
}



export type TrackerAttentionSeverity = "critical" | "high" | "normal";

export interface TrackerTask {
  taskId: string;
  partnerId: string;
  yearCreated: string;
  partnerName: string;
  status: "pendingCheckerReview" | "returnedForMaker" | "reviewed" | "emailSent" | "emailReceived";
  attentionSeverity: TrackerAttentionSeverity;
  secondaryTags: string[];
  riskTags: string[];
  documentValidationComment: string;
  makerUserId: string;
  checkerUserId?: string;
  checkerDecision?: "needsCorrection" | "resolve";
  severityOverride?: TrackerAttentionSeverity;
  feedbackComment?: string;
  createdAt: string;
  updatedAt: string;
  emailThread?: TrackerEmailThreadEntry[];
  emailRefCode?: string;
  uploadId?: string;
  uploadLink?: string;
  uploadExpiresAt?: string;
}

export interface TrackerMakerSendRequest {
  partnerId: string;
  yearCreated: string;
  attentionSeverity: TrackerAttentionSeverity;
  secondaryTags: string[];
  riskTags: string[];
  documentValidationComment: string;
}

export interface TrackerCheckerFeedbackRequest {
  decision: "needsCorrection" | "resolve";
  severityOverride?: TrackerAttentionSeverity;
  feedbackComment: string;
}

export interface TrackerSendNoticeRequest {
  partnerId: string;
  yearCreated: string;
  taskId: string;
  toEmail: string;
  subject: string;
  body: string;
}

export interface TrackerEmailThreadEntry {
  direction: "sent" | "received";
  fromEmail: string;
  toEmail: string;
  subject: string;
  body: string;
  timestamp: string;
}
