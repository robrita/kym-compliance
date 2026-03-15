export interface FieldReference {
  fileName: string;
  fieldName: string;
  fieldValue: string;
}

export interface ValidationFinding {
  category: string;
  verdict: "consistent" | "inconsistent";
  explanation: string;
  references: FieldReference[];
}

export interface DocumentSummary {
  fileName: string;
  fileMetadataId: string;
  fieldCount: number;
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
