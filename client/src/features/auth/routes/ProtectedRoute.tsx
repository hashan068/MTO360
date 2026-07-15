import { useEffect } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/features/auth/store/authStore';
import FullScreenLoader from '@/shared/components/feedback/FullScreenLoader';

export default function ProtectedRoute() {
  const location = useLocation();
  const { accessToken, isInitialized, isAuthenticating, initialize } = useAuthStore();
  useEffect(() => { if (!isInitialized) void initialize(); }, [initialize, isInitialized]);
  if (!isInitialized || isAuthenticating) return <FullScreenLoader message="Securing your workspace…" />;
  if (!accessToken) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}
