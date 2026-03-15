import { useQuery } from "@tanstack/react-query";
import { fetchPartnerDocuments } from "../services/upload-content.service";

export function usePartnerDocuments(partnerId: string | undefined) {
  return useQuery({
    queryKey: ["partnerDocuments", partnerId],
    queryFn: () => fetchPartnerDocuments(partnerId!),
    enabled: Boolean(partnerId),
  });
}
