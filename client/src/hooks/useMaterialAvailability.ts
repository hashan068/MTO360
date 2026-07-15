import { useState, useEffect, useCallback } from 'react';
import api from '@/shared/api/client';

export interface MaterialValidation {
  can_schedule: boolean;
  availability?: {
    all_available: boolean;
    missing_components: Array<{
      component_name: string;
      shortage: number;
      unit: string;
    }>;
  };
  estimated_ready_date?: string;
  blocking_reason?: string;
}

export const useMaterialAvailability = (manufacturingOrderId?: number) => {
  const [validation, setValidation] = useState<MaterialValidation | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchValidation = useCallback(async () => {
    if (!manufacturingOrderId) return;

    setLoading(true);
    setError(null);

    try {
      const response = await api.get<MaterialValidation>(
        `/api/material-availability/mo/${manufacturingOrderId}/validate`,
      );

      setValidation(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to fetch material availability');
      console.error('Error fetching material availability:', err);
    } finally {
      setLoading(false);
    }
  }, [manufacturingOrderId]);

  useEffect(() => {
    fetchValidation();
  }, [fetchValidation]);

  return {
    validation,
    loading,
    error,
    refetch: fetchValidation,
  };
};
