export interface EntityPair {
  key: string;
  value: string;
}

export interface PartnerDocument {
  fileMetadataId: string;
  originalFileName: string;
  contentType: string;
  blobUrl: string | null;
  docType: string | null;
  fileType: string | null;
  status: string;
  entities: EntityPair[];
  markdown: string | null;
  pageCount: number | null;
  extractedAt: string | null;
}

export interface PartnerDocumentsListResponse {
  documents: PartnerDocument[];
}
