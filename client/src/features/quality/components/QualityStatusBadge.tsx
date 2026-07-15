import { StatusBadge } from '@/shared/components/StatusBadge';

interface QualityStatusBadgeProps {
  type: 'inspection' | 'defect-severity' | 'defect-status' | 'ncr' | 'capa' | 'hold';
  value: string;
  className?: string;
}

export function QualityStatusBadge({ value, className }: QualityStatusBadgeProps) {
  return <span className={className}><StatusBadge status={value || 'N/A'} /></span>;
}
