import { useState } from 'react';
import { Badge, Button, Popover } from 'antd';
import { AlertOutlined } from '@ant-design/icons';
import { useNotifications } from '../hooks/useNotifications';
import NotificationPanel from './NotificationPanel';

export default function NotificationBell() {
  const notifications = useNotifications();
  const [open, setOpen] = useState(false);

  return (
    <Popover
      arrow={false}
      content={<NotificationPanel controller={notifications} onClose={() => setOpen(false)} />}
      open={open}
      onOpenChange={setOpen}
      placement="bottomRight"
      trigger="click"
    >
      <Badge count={notifications.unreadCount} overflowCount={99} size="small">
        <Button aria-label="Notifications" icon={<AlertOutlined />} type="text" />
      </Badge>
    </Popover>
  );
}
