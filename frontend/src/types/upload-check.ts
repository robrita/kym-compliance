export interface EntityReference {
  fileName: string;
  docType: string | null;
  entityKey: string;
  entityValue: string;
}

export interface ValidationFinding {
  category: string;
  verdict: "consistent" | "inconsistent";
  explanation: string;
  references: EntityReference[];
}

export interface DocumentSummary {
  fileName: string;
  fileMetadataId: string;
  docType: string | null;
  entityCount: number;
}

export interface UploadCheck {
  partnerId: string;
  status: "completed" | "partial" | "failed" | "not_found";
  overallVerdict: "consistent" | "inconsistent" | null;
  findings: ValidationFinding[];
  summary: string | null;
  detailedAnalysis: string | null;
  documentCount: number;
  documents: DocumentSummary[];
  errorMessage: string | null;
  createdAt: string | null;
  updatedAt: string | null;
}

export interface UploadCheckBatchResponse {
  results: UploadCheck[];
}
