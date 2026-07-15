import { Tag } from 'antd';
import styles from './StatusBadge.module.css';

type StatusTone = 'danger' | 'success' | 'information' | 'warning' | 'neutral';

export function StatusBadge({ status }: { status: string }) {
  const key = status.toLowerCase();
  const tone: StatusTone = key.includes('cancel') || key.includes('reject') || key.includes('fail') || key.includes('blocked')
    ? 'danger'
    : key.includes('complete') || key.includes('deliver') || key.includes('accept') || key === 'pass' || key === 'clear'
      ? 'success'
      : key.includes('progress') || key.includes('production') || key.includes('sent') || key.includes('schedule')
        ? 'information'
        : key.includes('pending') || key.includes('hold') || key.includes('exception')
          ? 'warning'
          : 'neutral';
  return <Tag className={`${styles.badge} ${styles[tone]}`}>{status.replaceAll('_', ' ')}</Tag>;
}
