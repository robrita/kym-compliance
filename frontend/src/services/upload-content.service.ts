import type { PartnerDocumentsListResponse } from "../types/upload-content";
import { apiFetch } from "./api-client";

export function fetchPartnerDocuments(
  partnerId: string,
): Promise<PartnerDocumentsListResponse> {
  return apiFetch<PartnerDocumentsListResponse>(
    `/partners/${encodeURIComponent(partnerId)}/documents`,
  );
}
