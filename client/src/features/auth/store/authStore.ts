import { AxiosError } from 'axios';
import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { AuthenticatedUser, createDemoSession, DemoPersona, fetchCurrentUser, login, logout, register } from '@/features/auth/api';
import { clearAuthTokens, refreshAccessToken, setAuthTokens } from '@/shared/api/client';
import { hasOidcSession, initializeOidc, isOidcConfigured, loginWithOidc, logoutFromOidc } from '@/features/auth/oidc';

interface AuthState {
  user: AuthenticatedUser | null;
  accessToken: string | null;
  isAuthenticating: boolean;
  isInitialized: boolean;
  oidcEnabled: boolean;
  error: string | null;
  initialize: () => Promise<void>;
  signIn: (username: string, password: string) => Promise<void>;
  signInWithOrganization: (returnPath?: string) => Promise<void>;
  signUp: (username: string, password: string) => Promise<void>;
  startDemo: (persona: DemoPersona) => Promise<void>;
  signOut: () => Promise<void>;
  setUser: (user: AuthenticatedUser | null) => void;
  setTokens: (access: string) => void;
}

function authError(error: unknown, fallback: string) {
  if (error instanceof AxiosError) {
    return (error.response?.data as { detail?: string } | undefined)?.detail ?? fallback;
  }
  return error instanceof Error ? error.message : fallback;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      accessToken: null,
      isAuthenticating: false,
      isInitialized: false,
      oidcEnabled: false,
      error: null,
      initialize: async () => {
        set({ isAuthenticating: true });
        try {
          const oidc = await initializeOidc();
          const access = oidc.token ?? await refreshAccessToken();
          if (access) setAuthTokens(access);
          const user = access ? await fetchCurrentUser() : null;
          set({ accessToken: access, user, oidcEnabled: oidc.enabled, isAuthenticating: false, isInitialized: true });
        } catch (error) {
          clearAuthTokens();
          set({
            accessToken: null,
            user: null,
            oidcEnabled: isOidcConfigured(),
            error: authError(error, 'Unable to establish your session. Please sign in again.'),
            isAuthenticating: false,
            isInitialized: true,
          });
        }
      },
      signIn: async (username, password) => {
        set({ isAuthenticating: true, error: null });
        try {
          const session = await login({ username, password });
          set({ accessToken: session.access, user: session.user, isAuthenticating: false, isInitialized: true });
        } catch (error) {
          set({ isAuthenticating: false, error: authError(error, 'Unable to sign in. Check your credentials and try again.') });
          throw error;
        }
      },
      signInWithOrganization: async (returnPath = '/dashboard') => {
        set({ isAuthenticating: true, error: null });
        try {
          await loginWithOidc(returnPath);
        } catch (error) {
          set({ isAuthenticating: false, error: authError(error, 'Organization sign-in is unavailable.') });
          throw error;
        }
      },
      signUp: async (username, password) => {
        set({ isAuthenticating: true, error: null });
        try {
          const session = await register({ username, password });
          set({ accessToken: session.access, user: session.user, isAuthenticating: false, isInitialized: true });
        } catch (error) {
          set({ isAuthenticating: false, error: authError(error, 'Unable to accept registration.') });
          throw error;
        }
      },
      startDemo: async (persona) => {
        set({ isAuthenticating: true, error: null });
        try {
          const session = await createDemoSession(persona);
          set({ accessToken: session.access, user: session.user, isAuthenticating: false, isInitialized: true });
        } catch (error) {
          set({ isAuthenticating: false, error: authError(error, 'The guided demo is not available in this environment.') });
          throw error;
        }
      },
      signOut: async () => {
        try { await logout(); } catch { /* Local cookie cleanup is best-effort for an OIDC session. */ }
        clearAuthTokens();
        set({ accessToken: null, user: null, error: null, isInitialized: true });
        if (hasOidcSession()) await logoutFromOidc();
      },
      setUser: (user) => set({ user }),
      setTokens: (access) => { setAuthTokens(access); set({ accessToken: access }); },
    }),
    { name: 'mto360-session', partialize: (state) => ({ user: state.user }) },
  ),
);
