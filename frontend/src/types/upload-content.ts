export interface FieldValue {
  value: string | number | null;
  confidence: number | null;
  type: string;
}

export interface PartnerDocument {
  fileMetadataId: string;
  originalFileName: string;
  contentType: string;
  blobUrl: string | null;
  fileType: string | null;
  status: string;
  fields: Record<string, FieldValue>;
  markdown: string | null;
  pageCount: number | null;
  extractedAt: string | null;
}

export interface PartnerDocumentsListResponse {
  documents: PartnerDocument[];
}
