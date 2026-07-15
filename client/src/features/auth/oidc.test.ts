import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({
  init: vi.fn(),
  login: vi.fn(),
  logout: vi.fn(),
  updateToken: vi.fn(),
  clearToken: vi.fn(),
  constructor: vi.fn(),
  setExternalTokenRefresher: vi.fn(),
  keycloak: {
    authenticated: false,
    token: undefined as string | undefined,
    init: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
    updateToken: vi.fn(),
    clearToken: vi.fn(),
  },
}));

vi.mock('keycloak-js', () => ({
  default: vi.fn((config) => {
    mocks.constructor(config);
    return mocks.keycloak;
  }),
}));
vi.mock('@/shared/api/client', () => ({
  setExternalTokenRefresher: mocks.setExternalTokenRefresher,
}));

import {
  initializeOidc,
  isOidcConfigured,
  loginWithOidc,
  refreshOidcAccessToken,
  resetOidcForTests,
} from './oidc';

describe('Keycloak OIDC adapter', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    resetOidcForTests();
    mocks.keycloak.authenticated = false;
    mocks.keycloak.token = undefined;
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        oidc_enabled: true,
        oidc_url: '/auth',
        oidc_realm: 'mto360',
        oidc_client_id: 'mto360-web',
      }),
    }));
  });

  it('initializes standard authorization code flow with S256 PKCE', async () => {
    mocks.keycloak.init.mockResolvedValueOnce(true);
    mocks.keycloak.authenticated = true;
    mocks.keycloak.token = 'oidc-access';

    await expect(initializeOidc()).resolves.toEqual({
      enabled: true,
      authenticated: true,
      token: 'oidc-access',
    });
    expect(mocks.constructor).toHaveBeenCalledWith({ url: '/auth', realm: 'mto360', clientId: 'mto360-web' });
    expect(mocks.keycloak.init).toHaveBeenCalledWith(expect.objectContaining({
      flow: 'standard', pkceMethod: 'S256', onLoad: 'check-sso', checkLoginIframe: false,
    }));
    expect(mocks.setExternalTokenRefresher).toHaveBeenCalledWith(refreshOidcAccessToken);
  });

  it('redirects through Keycloak and refreshes tokens only for an OIDC session', async () => {
    mocks.keycloak.init.mockResolvedValueOnce(false);
    await initializeOidc();
    await loginWithOidc('/orders');
    expect(mocks.keycloak.login).toHaveBeenCalledWith({ redirectUri: 'http://localhost:3000/orders' });

    mocks.keycloak.authenticated = true;
    mocks.keycloak.token = 'refreshed-token';
    mocks.keycloak.updateToken.mockResolvedValueOnce(true);
    await expect(refreshOidcAccessToken()).resolves.toBe('refreshed-token');
    expect(mocks.keycloak.updateToken).toHaveBeenCalledWith(30);
  });

  it('retains configured provider state and permits retry after initialization failure', async () => {
    mocks.keycloak.init.mockRejectedValueOnce(new Error('callback failed'));
    await expect(initializeOidc()).rejects.toThrow('callback failed');
    expect(isOidcConfigured()).toBe(true);

    mocks.keycloak.init.mockResolvedValueOnce(false);
    await expect(initializeOidc()).resolves.toMatchObject({ enabled: true, authenticated: false });
    expect(mocks.constructor).toHaveBeenCalledTimes(2);
  });
});
