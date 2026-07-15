import { AxiosError } from 'axios';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({
  login: vi.fn(), register: vi.fn(), createDemoSession: vi.fn(), fetchCurrentUser: vi.fn(), logout: vi.fn(),
  clearAuthTokens: vi.fn(), refreshAccessToken: vi.fn(), setAuthTokens: vi.fn(),
  initializeOidc: vi.fn(), isOidcConfigured: vi.fn(), loginWithOidc: vi.fn(), logoutFromOidc: vi.fn(), hasOidcSession: vi.fn(),
}));
vi.mock('@/features/auth/api', () => ({
  login: mocks.login, register: mocks.register, createDemoSession: mocks.createDemoSession,
  fetchCurrentUser: mocks.fetchCurrentUser, logout: mocks.logout,
}));
vi.mock('@/shared/api/client', () => ({
  clearAuthTokens: mocks.clearAuthTokens, refreshAccessToken: mocks.refreshAccessToken, setAuthTokens: mocks.setAuthTokens,
}));
vi.mock('@/features/auth/oidc', () => ({
  initializeOidc: mocks.initializeOidc,
  isOidcConfigured: mocks.isOidcConfigured,
  loginWithOidc: mocks.loginWithOidc,
  logoutFromOidc: mocks.logoutFromOidc,
  hasOidcSession: mocks.hasOidcSession,
}));

import { useAuthStore } from './authStore';

const user = { id: 1, username: 'sales', email: 'sales@demo.local', roles: ['Sales'], permissions: ['sales.orders.read'], is_superuser: false };
const session = { access: 'access-token', token_type: 'bearer', user };

describe('in-memory authentication state', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    mocks.initializeOidc.mockResolvedValue({ enabled: false, authenticated: false, token: null });
    mocks.isOidcConfigured.mockReturnValue(false);
    mocks.hasOidcSession.mockReturnValue(false);
    useAuthStore.setState({ user: null, accessToken: null, isAuthenticating: false, isInitialized: false, oidcEnabled: false, error: null });
  });

  it('initializes from the secure refresh cookie and resolves the current user', async () => {
    mocks.refreshAccessToken.mockResolvedValueOnce('refreshed');
    mocks.fetchCurrentUser.mockResolvedValueOnce(user);
    await useAuthStore.getState().initialize();
    expect(useAuthStore.getState()).toMatchObject({ accessToken: 'refreshed', user, isInitialized: true, isAuthenticating: false });
  });

  it('initializes an anonymous session when no refresh cookie exists', async () => {
    mocks.refreshAccessToken.mockResolvedValueOnce(null);
    await useAuthStore.getState().initialize();
    expect(mocks.fetchCurrentUser).not.toHaveBeenCalled();
    expect(useAuthStore.getState()).toMatchObject({ accessToken: null, user: null, isInitialized: true });
  });

  it('uses an in-memory OIDC token before attempting local cookie refresh', async () => {
    mocks.initializeOidc.mockResolvedValueOnce({ enabled: true, authenticated: true, token: 'oidc-token' });
    mocks.fetchCurrentUser.mockResolvedValueOnce(user);
    await useAuthStore.getState().initialize();
    expect(mocks.refreshAccessToken).not.toHaveBeenCalled();
    expect(mocks.setAuthTokens).toHaveBeenCalledWith('oidc-token');
    expect(useAuthStore.getState()).toMatchObject({ accessToken: 'oidc-token', user, oidcEnabled: true });
  });

  it('preserves organization sign-in when backend provisioning rejects an OIDC token', async () => {
    mocks.initializeOidc.mockResolvedValueOnce({ enabled: true, authenticated: true, token: 'oidc-token' });
    mocks.isOidcConfigured.mockReturnValueOnce(true);
    const response = { data: { detail: 'External token has no subject' }, status: 401, statusText: 'Unauthorized', headers: {}, config: { headers: {} } };
    mocks.fetchCurrentUser.mockRejectedValueOnce(new AxiosError('denied', '401', undefined, undefined, response as any));

    await useAuthStore.getState().initialize();

    expect(mocks.clearAuthTokens).toHaveBeenCalled();
    expect(useAuthStore.getState()).toMatchObject({
      accessToken: null,
      user: null,
      oidcEnabled: true,
      error: 'External token has no subject',
      isInitialized: true,
    });
  });

  it('starts organization sign-in through the OIDC adapter', async () => {
    mocks.loginWithOidc.mockResolvedValueOnce(undefined);
    await useAuthStore.getState().signInWithOrganization('/orders');
    expect(mocks.loginWithOidc).toHaveBeenCalledWith('/orders');
  });

  it('clears all state after refresh failure', async () => {
    mocks.refreshAccessToken.mockRejectedValueOnce(new Error('expired'));
    await useAuthStore.getState().initialize();
    expect(mocks.clearAuthTokens).toHaveBeenCalled();
    expect(useAuthStore.getState()).toMatchObject({ accessToken: null, user: null, isInitialized: true });
  });

  it.each([
    ['signIn', () => useAuthStore.getState().signIn('sales', 'secret'), mocks.login],
    ['signUp', () => useAuthStore.getState().signUp('sales', 'secret'), mocks.register],
    ['startDemo', () => useAuthStore.getState().startDemo('sales'), mocks.createDemoSession],
  ])('%s stores the returned access token and identity', async (_name, execute, request) => {
    request.mockResolvedValueOnce(session);
    await execute();
    expect(useAuthStore.getState()).toMatchObject({ accessToken: 'access-token', user, isInitialized: true, isAuthenticating: false, error: null });
  });

  it('surfaces server, native and fallback authentication errors', async () => {
    const response = { data: { detail: 'Invitation required' }, status: 403, statusText: 'Forbidden', headers: {}, config: { headers: {} } };
    mocks.login.mockRejectedValueOnce(new AxiosError('denied', '403', undefined, undefined, response as any));
    await expect(useAuthStore.getState().signIn('sales', 'wrong')).rejects.toThrow();
    expect(useAuthStore.getState().error).toBe('Invitation required');

    mocks.register.mockRejectedValueOnce(new Error('network down'));
    await expect(useAuthStore.getState().signUp('sales', 'secret')).rejects.toThrow('network down');
    expect(useAuthStore.getState().error).toBe('network down');

    mocks.createDemoSession.mockRejectedValueOnce('unknown');
    await expect(useAuthStore.getState().startDemo('sales')).rejects.toBe('unknown');
    expect(useAuthStore.getState().error).toBe('The guided demo is not available in this environment.');
  });

  it('logs out, clears memory, and supports explicit identity/token updates', async () => {
    mocks.logout.mockResolvedValueOnce(undefined);
    useAuthStore.getState().setUser(user);
    useAuthStore.getState().setTokens('manual-token');
    expect(mocks.setAuthTokens).toHaveBeenCalledWith('manual-token');
    await useAuthStore.getState().signOut();
    expect(mocks.logout).toHaveBeenCalled();
    expect(mocks.clearAuthTokens).toHaveBeenCalled();
    expect(useAuthStore.getState()).toMatchObject({ accessToken: null, user: null, isInitialized: true, error: null });
  });

  it('ends the Keycloak session after clearing local state', async () => {
    mocks.logout.mockResolvedValueOnce(undefined);
    mocks.hasOidcSession.mockReturnValueOnce(true);
    mocks.logoutFromOidc.mockResolvedValueOnce(undefined);
    await useAuthStore.getState().signOut();
    expect(mocks.logoutFromOidc).toHaveBeenCalledOnce();
  });
});
