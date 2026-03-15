import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchUploadCheck, triggerUploadCheck } from "../services/upload-check.service";

export function useUploadCheck(partnerId: string | undefined, enabled = false) {
  return useQuery({
    queryKey: ["uploadCheck", partnerId],
    queryFn: () => fetchUploadCheck(partnerId!),
    enabled: enabled && Boolean(partnerId),
    retry: false,
  });
}

export function useTriggerUploadCheck() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (partnerIds: string[]) => triggerUploadCheck(partnerIds),
    onSuccess: (_data, partnerIds) => {
      for (const pid of partnerIds) {
        queryClient.invalidateQueries({ queryKey: ["uploadCheck", pid] });
      }
    },
  });
}
