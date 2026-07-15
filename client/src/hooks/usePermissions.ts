import { useCallback } from 'react';
import { useAuthStore } from '@/features/auth/store/authStore';

const EMPTY_PERMISSIONS: string[] = [];

/**
 * Permission state is part of the canonical /api/auth/me session contract.
 * Keeping it in the auth store prevents a second, user-id based request and
 * guarantees navigation and actions evaluate the same permission snapshot.
 */
export const usePermissions = () => {
  const user = useAuthStore((state) => state.user);
  const isAuthenticating = useAuthStore((state) => state.isAuthenticating);
  const initialize = useAuthStore((state) => state.initialize);
  const permissions = user?.permissions ?? EMPTY_PERMISSIONS;
  const isSuperuser = user?.is_superuser ?? false;

  const hasPermission = useCallback(
    (permission: string) => isSuperuser || permissions.includes(permission),
    [isSuperuser, permissions],
  );
  const hasAnyPermission = useCallback(
    (required: string[]) => isSuperuser || required.some((item) => permissions.includes(item)),
    [isSuperuser, permissions],
  );
  const hasAllPermissions = useCallback(
    (required: string[]) => isSuperuser || required.every((item) => permissions.includes(item)),
    [isSuperuser, permissions],
  );

  return {
    permissions,
    isSuperuser,
    loading: isAuthenticating,
    error: null,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    refetch: initialize,
  };
};
