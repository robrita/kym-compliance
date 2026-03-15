import { apiFetch } from "./api-client";
import type { UploadCheck, UploadCheckBatchResponse } from "../types/upload-check";

export function fetchUploadCheck(partnerId: string): Promise<UploadCheck> {
  return apiFetch<UploadCheck>(`/upload-checks/${encodeURIComponent(partnerId)}`);
}

export function triggerUploadCheck(partnerIds: string[]): Promise<UploadCheckBatchResponse> {
  return apiFetch<UploadCheckBatchResponse>(`/upload-checks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ partnerIds }),
  });
}
