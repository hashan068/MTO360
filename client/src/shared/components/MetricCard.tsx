import type { ComponentType, CSSProperties } from 'react';
import { Card, Flex, Statistic, Typography } from 'antd';
import { FallOutlined, RiseOutlined } from '@ant-design/icons';
import styles from './MetricCard.module.css';

type MetricIcon = ComponentType<{ className?: string; style?: CSSProperties }>;
type Accent = 'primary' | 'success' | 'warning' | 'destructive';

export interface MetricCardProps {
  label: string;
  value: string | number;
  hint?: string;
  trend?: number;
  icon: MetricIcon;
  accent?: Accent;
}

export function MetricCard({ label, value, hint, trend, icon: Icon, accent = 'primary' }: MetricCardProps) {
  const trendPositive = trend !== undefined && trend >= 0;
  return (
    <Card className={styles.card}>
      <Flex justify="space-between" align="flex-start" gap="middle">
        <Statistic title={label} value={value} />
        <span className={`${styles.icon} ${styles[accent]}`} aria-hidden="true">
          <Icon />
        </span>
      </Flex>
      {(trend !== undefined || hint) && (
        <Flex className={styles.footer} align="center" gap="small">
          {trend !== undefined && (
            <Typography.Text type={trendPositive ? 'success' : 'danger'} strong>
              {trendPositive ? <RiseOutlined /> : <FallOutlined />} {Math.abs(trend)}%
            </Typography.Text>
          )}
          {hint && <Typography.Text type="secondary">{hint}</Typography.Text>}
        </Flex>
      )}
    </Card>
  );
}
