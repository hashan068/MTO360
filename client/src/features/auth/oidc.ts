import Keycloak from 'keycloak-js';
import { setExternalTokenRefresher } from '@/shared/api/client';

interface AuthConfig {
  oidc_enabled: boolean;
  oidc_url?: string | null;
  oidc_realm?: string | null;
  oidc_client_id?: string | null;
}

export interface OidcInitialization {
  enabled: boolean;
  authenticated: boolean;
  token: string | null;
}

let keycloak: Keycloak | null = null;
let initialization: Promise<OidcInitialization> | null = null;
let configured = false;

async function loadConfig(): Promise<AuthConfig> {
  const baseUrl = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
  const response = await fetch(`${baseUrl}/api/auth/config`, {
    credentials: 'include',
    headers: { Accept: 'application/json' },
  });
  if (!response.ok) throw new Error('Unable to load authentication configuration.');
  return response.json() as Promise<AuthConfig>;
}

export async function refreshOidcAccessToken(): Promise<string | null | undefined> {
  if (!keycloak?.authenticated) return undefined;
  try {
    await keycloak.updateToken(30);
    return keycloak.token ?? null;
  } catch {
    keycloak.clearToken();
    return null;
  }
}

export function initializeOidc(): Promise<OidcInitialization> {
  if (!initialization) {
    initialization = (async () => {
      const config = await loadConfig();
      configured = config.oidc_enabled;
      if (!config.oidc_enabled) return { enabled: false, authenticated: false, token: null };
      if (!config.oidc_url || !config.oidc_realm || !config.oidc_client_id) {
        throw new Error('External authentication is enabled but incomplete.');
      }
      keycloak = new Keycloak({
        url: config.oidc_url,
        realm: config.oidc_realm,
        clientId: config.oidc_client_id,
      });
      setExternalTokenRefresher(refreshOidcAccessToken);
      const authenticated = await keycloak.init({
        onLoad: 'check-sso',
        flow: 'standard',
        pkceMethod: 'S256',
        checkLoginIframe: false,
      });
      return { enabled: true, authenticated, token: keycloak.token ?? null };
    })();
    void initialization.catch(() => {
      initialization = null;
    });
  }
  return initialization;
}

export function isOidcConfigured(): boolean {
  return configured;
}

export async function loginWithOidc(returnPath = '/dashboard'): Promise<void> {
  const state = await initializeOidc();
  if (!state.enabled || !keycloak) throw new Error('Organization sign-in is not enabled.');
  const redirectUri = new URL(returnPath, window.location.origin).href;
  await keycloak.login({ redirectUri });
}

export function hasOidcSession(): boolean {
  return Boolean(keycloak?.authenticated);
}

export async function logoutFromOidc(): Promise<void> {
  if (!keycloak?.authenticated) return;
  await keycloak.logout({ redirectUri: new URL('/login', window.location.origin).href });
}

export function resetOidcForTests(): void {
  keycloak = null;
  initialization = null;
  configured = false;
  setExternalTokenRefresher(null);
}
