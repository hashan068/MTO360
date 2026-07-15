import axios, { AxiosError, AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';

export interface RefreshTokenResponse { access: string; user?: unknown }
type RequestConfigWithRetry = AxiosRequestConfig & { _retry?: boolean };

const baseURL = import.meta.env.VITE_API_URL;
let accessTokenInMemory: string | null = null;
let refreshPromise: Promise<string | null> | null = null;
let externalTokenRefresher: (() => Promise<string | null | undefined>) | null = null;

const api: AxiosInstance = axios.create({
  baseURL,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

const refreshClient: AxiosInstance = axios.create({
  baseURL,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

export function getAccessToken(): string | null { return accessTokenInMemory; }
export function setAuthTokens(accessToken: string): void { accessTokenInMemory = accessToken; }
export function clearAuthTokens(): void { accessTokenInMemory = null; }
export function setExternalTokenRefresher(
  refresher: (() => Promise<string | null | undefined>) | null,
): void { externalTokenRefresher = refresher; }

function isSessionBootstrapRequest(url?: string): boolean {
  return Boolean(url && [
    '/api/auth/login',
    '/api/auth/refresh',
    '/api/register',
    '/api/token',
    '/api/demo/session',
  ].some((path) => url.includes(path)));
}

async function requestAccessTokenRefresh(): Promise<string | null> {
  if (externalTokenRefresher) {
    const externalToken = await externalTokenRefresher();
    if (externalToken !== undefined) {
      if (externalToken) setAuthTokens(externalToken);
      else clearAuthTokens();
      return externalToken;
    }
  }
  try {
    const { data } = await refreshClient.post<RefreshTokenResponse>('/api/auth/refresh', {});
    if (!data.access) return null;
    setAuthTokens(data.access);
    return data.access;
  } catch {
    clearAuthTokens();
    return null;
  }
}

export async function refreshAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = requestAccessTokenRefresh().finally(() => { refreshPromise = null; });
  }
  return refreshPromise;
}

api.interceptors.request.use((config) => {
  if (accessTokenInMemory && config.headers) config.headers.Authorization = `Bearer ${accessTokenInMemory}`;
  return config;
});

api.interceptors.response.use(
  (response: AxiosResponse) => response,
  async (error: AxiosError) => {
    const { response, config } = error;
    if (!response || !config || response.status !== 401) return Promise.reject(error);
    const requestConfig = config as RequestConfigWithRetry;
    if (requestConfig._retry || isSessionBootstrapRequest(config.url)) {
      clearAuthTokens();
      return Promise.reject(error);
    }
    requestConfig._retry = true;
    const access = await refreshAccessToken();
    if (!access) return Promise.reject(error);
    requestConfig.headers = { ...requestConfig.headers, Authorization: `Bearer ${access}` };
    return api(requestConfig);
  },
);

export function createCrudApi<TItem, TCreate = Partial<TItem>, TUpdate = Partial<TItem>>(resourcePath: string) {
  const normalizedPath = resourcePath.startsWith('/') ? resourcePath : `/${resourcePath}`;
  const collectionPath = normalizedPath.endsWith('/') ? normalizedPath : `${normalizedPath}/`;
  return {
    async list(params?: Record<string, unknown>): Promise<TItem[]> { return (await api.get<TItem[]>(collectionPath, { params })).data; },
    async retrieve(id: string | number, params?: Record<string, unknown>): Promise<TItem> { return (await api.get<TItem>(`${normalizedPath}/${id}`, { params })).data; },
    async create(payload: TCreate): Promise<TItem> { return (await api.post<TItem>(collectionPath, payload)).data; },
    async update(id: string | number, payload: TUpdate): Promise<TItem> { return (await api.put<TItem>(`${normalizedPath}/${id}`, payload)).data; },
    async partialUpdate(id: string | number, payload: Partial<TUpdate>): Promise<TItem> { return (await api.patch<TItem>(`${normalizedPath}/${id}`, payload)).data; },
    async remove(id: string | number): Promise<void> { await api.delete(`${normalizedPath}/${id}`); },
  };
}

export default api;
