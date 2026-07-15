import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/shared/api/client';

const API_BASE = '/api/quality/rework';

export const useReworkQueue = (filters?: { status?: string }) => {
  return useQuery({
    queryKey: ['rework', 'queue', filters],
    queryFn: async () => {
      const { data } = await api.get(`${API_BASE}/queue`, { params: filters });
      return data;
    },
  });
};

export const useStartRework = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: number) => {
      const { data } = await api.post(`${API_BASE}/${id}/start`);
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rework', 'queue'] });
    },
  });
};

export const useCompleteRework = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, notes }: { id: number; notes: string }) => {
      const { data } = await api.post(`${API_BASE}/${id}/complete`, { notes });
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rework', 'queue'] });
    },
  });
};
