import { Alert, Button, Empty, Flex, List, Spin, Typography } from 'antd';
import {
  AlertOutlined,
  CheckOutlined,
  CloseOutlined,
  ExclamationCircleOutlined,
  InfoCircleOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import { useNotifications, type Notification } from '../hooks/useNotifications';
import { useNavigate } from 'react-router-dom';
import styles from './NotificationPanel.module.css';

interface NotificationPanelProps {
  controller: ReturnType<typeof useNotifications>;
  onClose: () => void;
}

const severity = {
  error: { color: 'var(--ant-color-error)', icon: ExclamationCircleOutlined },
  warning: { color: 'var(--ant-color-warning)', icon: WarningOutlined },
  info: { color: 'var(--ant-color-info)', icon: InfoCircleOutlined },
} as const;

const formatTimestamp = (timestamp: string) => {
  const date = new Date(timestamp);
  const minutes = Math.floor((Date.now() - date.getTime()) / 60_000);
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes}m ago`;
  if (minutes < 1_440) return `${Math.floor(minutes / 60)}h ago`;
  return new Intl.DateTimeFormat().format(date);
};

export default function NotificationPanel({ controller, onClose }: NotificationPanelProps) {
  const { notifications, loading, error, markAsRead, markAllAsRead } = controller;
  const navigate = useNavigate();

  const openNotification = (notification: Notification) => {
    if (!notification.read) void markAsRead(notification.id);
    if (notification.action_url) {
      navigate(notification.action_url);
      onClose();
    }
  };

  return (
    <section className={styles.panel} aria-label="Notifications">
      <Flex align="center" justify="space-between" gap="small" className={styles.header}>
        <Typography.Title level={5} className={styles.title}>Notifications</Typography.Title>
        <Flex gap={4}>
          {notifications.some((item) => !item.read) && (
            <Button icon={<CheckOutlined />} onClick={() => void markAllAsRead()} size="small" type="link">
              Mark all read
            </Button>
          )}
          <Button aria-label="Close notifications" icon={<CloseOutlined />} onClick={onClose} size="small" type="text" />
        </Flex>
      </Flex>
      {error && <Alert message={error} showIcon type="error" className={styles.alert} />}
      <Spin spinning={loading}>
        <List
          className={styles.list}
          dataSource={notifications}
          locale={{ emptyText: <Empty image={<AlertOutlined />} description="No notifications" /> }}
          renderItem={(notification) => {
            const presentation = severity[notification.severity] ?? severity.info;
            const SeverityIcon = presentation.icon;
            return (
              <List.Item
                className={notification.read ? styles.item : `${styles.item} ${styles.unread}`}
                onClick={() => openNotification(notification)}
                role="button"
                tabIndex={0}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') openNotification(notification);
                }}
              >
                <List.Item.Meta
                  avatar={<SeverityIcon style={{ color: presentation.color, fontSize: 18 }} />}
                  description={formatTimestamp(notification.timestamp)}
                  title={<Typography.Text>{notification.message}</Typography.Text>}
                />
              </List.Item>
            );
          }}
        />
      </Spin>
    </section>
  );
}
