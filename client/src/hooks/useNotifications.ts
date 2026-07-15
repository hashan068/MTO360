import { useState, useEffect, useCallback } from 'react';
import { isAxiosError } from 'axios';
import api from '@/shared/api/client';
import { useAuthStore } from '@/features/auth/store/authStore';

export interface Notification {
  id: number;
  user_id: number;
  message: string;
  read: boolean;
  timestamp: string;
  notification_type: string;
  related_entity_type?: string;
  related_entity_id?: number;
  severity: 'info' | 'warning' | 'error';
  action_url?: string;
}

export const useNotifications = () => {
  const accessToken = useAuthStore((state) => state.accessToken);
  const user = useAuthStore((state) => state.user);
  const canReadNotifications = Boolean(
    accessToken
    && user
    && (user.is_superuser || user.permissions.includes('notifications.read')),
  );
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchNotifications = useCallback(async () => {
    if (!canReadNotifications) {
      setNotifications([]);
      setUnreadCount(0);
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);

    try {
      const response = await api.get<Notification[]>('/api/notifications/');

      const items = Array.isArray(response.data) ? response.data : [];
      setNotifications(items);
      setUnreadCount(items.filter((notification) => !notification.read).length);
    } catch (error: unknown) {
      const detail = isAxiosError<{ detail?: string }>(error)
        ? error.response?.data?.detail
        : undefined;
      setError(detail || 'Failed to fetch notifications');
    } finally {
      setLoading(false);
    }
  }, [canReadNotifications]);

  const markAsRead = useCallback(async (notificationId: number) => {
    try {
      await api.patch(`/api/notifications/${notificationId}/read`);

      // Update local state
      setNotifications(prev =>
        prev.map(n => (n.id === notificationId ? { ...n, read: true } : n))
      );
      setUnreadCount(prev => Math.max(0, prev - 1));
    } catch (error: unknown) {
      const detail = isAxiosError<{ detail?: string }>(error)
        ? error.response?.data?.detail
        : undefined;
      setError(detail || 'Failed to mark notification as read');
    }
  }, []);

  const markAllAsRead = useCallback(async () => {
    try {
      const unreadIds = notifications.filter(n => !n.read).map(n => n.id);

      await Promise.all(
        unreadIds.map(id =>
          api.patch(`/api/notifications/${id}/read`)
        )
      );

      setNotifications(prev => prev.map(n => ({ ...n, read: true })));
      setUnreadCount(0);
    } catch (error: unknown) {
      const detail = isAxiosError<{ detail?: string }>(error)
        ? error.response?.data?.detail
        : undefined;
      setError(detail || 'Failed to mark notifications as read');
    }
  }, [notifications]);

  useEffect(() => {
    if (!canReadNotifications) return undefined;
    fetchNotifications();

    // Poll for new notifications every 30 seconds
    const interval = setInterval(fetchNotifications, 30000);

    return () => clearInterval(interval);
  }, [canReadNotifications, fetchNotifications]);

  return {
    notifications,
    unreadCount,
    loading,
    error,
    fetchNotifications,
    markAsRead,
    markAllAsRead,
  };
};
