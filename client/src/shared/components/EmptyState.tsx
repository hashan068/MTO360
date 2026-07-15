import type { ComponentType, CSSProperties, ReactNode } from 'react';
import { Empty, Space, Typography } from 'antd';
import { InboxOutlined } from '@ant-design/icons';

type EmptyIcon = ComponentType<{ className?: string; style?: CSSProperties }>;

export function EmptyState({ title, description, action, icon: Icon = InboxOutlined }: { title: string; description: string; action?: ReactNode; icon?: EmptyIcon }) {
  return (
    <Empty
      image={<Icon style={{ color: 'var(--ant-color-text-quaternary)', fontSize: 34 }} />}
      description={(
        <Space direction="vertical" size={2}>
          <Typography.Text strong>{title}</Typography.Text>
          <Typography.Text type="secondary">{description}</Typography.Text>
        </Space>
      )}
    >
      {action}
    </Empty>
  );
}
