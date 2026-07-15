import React, { ReactNode } from 'react';
import { usePermissions } from '../hooks/usePermissions';
import { LockOutlined } from '@ant-design/icons';
import styles from './ProtectedAction.module.css';

interface ProtectedActionProps {
  permission?: string;
  anyPermissions?: string[];
  allPermissions?: string[];
  children: ReactNode;
  fallback?: ReactNode;
  showLocked?: boolean;
}

/**
 * Component to protect UI elements based on user permissions
 * 
 * Usage:
 * <ProtectedAction permission="production.schedule.create">
 *   <button>Create Schedule</button>
 * </ProtectedAction>
 */
const ProtectedAction: React.FC<ProtectedActionProps> = ({
  permission,
  anyPermissions,
  allPermissions,
  children,
  fallback,
  showLocked = false,
}) => {
  const { hasPermission, hasAnyPermission, hasAllPermissions, loading } = usePermissions();

  if (loading) {
    return null;
  }

  let hasAccess = false;

  if (permission) {
    hasAccess = hasPermission(permission);
  } else if (anyPermissions && anyPermissions.length > 0) {
    hasAccess = hasAnyPermission(anyPermissions);
  } else if (allPermissions && allPermissions.length > 0) {
    hasAccess = hasAllPermissions(allPermissions);
  } else {
    // No permission specified, allow access
    hasAccess = true;
  }

  if (hasAccess) {
    return <>{children}</>;
  }

  if (fallback) {
    return <>{fallback}</>;
  }

  if (showLocked) {
    return (
      <span className={styles.locked} aria-label="Action unavailable: insufficient permission">
        <span className={styles.content} aria-hidden="true">
          {children}
        </span>
        <span className={styles.overlay} aria-hidden="true"><LockOutlined /></span>
      </span>
    );
  }

  return null;
};

export default ProtectedAction;

