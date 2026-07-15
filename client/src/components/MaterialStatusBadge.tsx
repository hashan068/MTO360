import { Flex, Tag, Typography } from 'antd';
import { CheckCircleOutlined, ClockCircleOutlined, StopOutlined } from '@ant-design/icons';

interface MaterialStatusBadgeProps {
  canSchedule: boolean;
  estimatedReadyDate?: string;
  blockingReason?: string;
  showDetails?: boolean;
}

const formatDate = (dateString?: string) => dateString
  ? new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(new Date(dateString))
  : 'Unknown';

export default function MaterialStatusBadge({
  canSchedule,
  estimatedReadyDate,
  blockingReason,
  showDetails = false,
}: MaterialStatusBadgeProps) {
  if (canSchedule) {
    return (
      <Flex align="center" gap="small" wrap>
        <Tag color="success" icon={<CheckCircleOutlined />}>Materials ready</Tag>
        {showDetails && <Typography.Text type="secondary">All components available</Typography.Text>}
      </Flex>
    );
  }

  if (estimatedReadyDate) {
    return (
      <Flex align="center" gap="small" wrap>
        <Tag color="warning" icon={<ClockCircleOutlined />}>Materials pending</Tag>
        {showDetails && <Typography.Text type="secondary">Expected: {formatDate(estimatedReadyDate)}</Typography.Text>}
      </Flex>
    );
  }

  return (
    <Flex vertical gap={2} align="flex-start">
      <Tag color="error" icon={<StopOutlined />}>Materials unavailable</Tag>
      {showDetails && blockingReason && <Typography.Text type="danger">{blockingReason}</Typography.Text>}
    </Flex>
  );
}
