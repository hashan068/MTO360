import api, { clearAuthTokens, setAuthTokens } from '@/shared/api/client';

export interface LoginPayload { username: string; password: string }
export interface AuthenticatedUser {
  id: number;
  username: string;
  email?: string | null;
  roles: string[];
  permissions: string[];
  is_superuser: boolean;
}
export interface LoginResponse { access: string; refresh?: string | null; token_type: string; user: AuthenticatedUser }
export type DemoPersona = 'executive' | 'sales' | 'planner' | 'operator' | 'quality';

function rememberSession(data: LoginResponse) { setAuthTokens(data.access); return data; }

export async function login(payload: LoginPayload): Promise<LoginResponse> {
  return rememberSession((await api.post<LoginResponse>('/api/auth/login', payload)).data);
}
export async function register(payload: LoginPayload): Promise<LoginResponse> {
  return rememberSession((await api.post<LoginResponse>('/api/register', payload)).data);
}
export async function createDemoSession(persona: DemoPersona): Promise<LoginResponse> {
  return rememberSession((await api.post<LoginResponse>('/api/demo/session', { persona })).data);
}
export async function fetchCurrentUser(): Promise<AuthenticatedUser> {
  return (await api.get<AuthenticatedUser>('/api/auth/me')).data;
}
export async function logout(): Promise<void> {
  try { await api.post('/api/auth/logout'); } finally { clearAuthTokens(); }
}
