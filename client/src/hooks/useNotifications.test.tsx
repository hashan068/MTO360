import { renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({
  get: vi.fn(),
  patch: vi.fn(),
  auth: {
    accessToken: 'access-token' as string | null,
    user: {
      id: 1,
      username: 'quality',
      roles: ['Quality'],
      permissions: ['notifications.read'],
      is_superuser: false,
    } as any,
  },
}));

vi.mock('@/shared/api/client', () => ({ default: { get: mocks.get, patch: mocks.patch } }));
vi.mock('@/features/auth/store/authStore', () => ({
  useAuthStore: (selector: (state: typeof mocks.auth) => unknown) => selector(mocks.auth),
}));

import { useNotifications } from './useNotifications';

describe('notifications session behavior', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.auth.accessToken = 'access-token';
    mocks.auth.user.permissions = ['notifications.read'];
  });

  it('fetches once through the authenticated client and computes unread count', async () => {
    mocks.get.mockResolvedValueOnce({ data: [
      { id: 1, read: false, message: 'Inspection assigned' },
      { id: 2, read: true, message: 'Order released' },
    ] });

    const { result } = renderHook(() => useNotifications());

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(mocks.get).toHaveBeenCalledTimes(1);
    expect(mocks.get).toHaveBeenCalledWith('/api/notifications/');
    expect(result.current.unreadCount).toBe(1);
  });

  it('does not poll when the current persona lacks notification permission', async () => {
    mocks.auth.user.permissions = [];

    const { result } = renderHook(() => useNotifications());

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(mocks.get).not.toHaveBeenCalled();
    expect(result.current.notifications).toEqual([]);
  });
});
