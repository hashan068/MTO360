import type { ReactNode } from 'react';
import { Flex, Typography } from 'antd';
import styles from './PageHeader.module.css';

export function PageHeader({ eyebrow, title, description, actions }: { eyebrow?: string; title: string; description?: string; actions?: ReactNode }) {
  return (
    <Flex className={styles.header} align="flex-end" justify="space-between" gap="large" wrap>
      <div className={styles.copy}>
        {eyebrow && <Typography.Text className={styles.eyebrow}>{eyebrow}</Typography.Text>}
        <Typography.Title level={2} className={styles.title}>{title}</Typography.Title>
        {description && <Typography.Paragraph type="secondary" className={styles.description}>{description}</Typography.Paragraph>}
      </div>
      {actions && <Flex className={styles.actions} align="center" gap="small" wrap>{actions}</Flex>}
    </Flex>
  );
}
