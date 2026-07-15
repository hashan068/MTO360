import type { QuotationStatus, RFQStatus, SalesOrderStatus } from '@/features/sales/types';
import { StatusBadge as SemanticStatusBadge } from '@/shared/components/StatusBadge';

type StatusType = RFQStatus | QuotationStatus | SalesOrderStatus;

export function StatusBadge({ status, isExpired = false }: { status: StatusType; isExpired?: boolean }) {
  return <SemanticStatusBadge status={isExpired && ['quotation', 'quotation_sent'].includes(status) ? `${status}_expired` : status} />;
}
