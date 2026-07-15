import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({
  post: vi.fn(), get: vi.fn(), setAuthTokens: vi.fn(), clearAuthTokens: vi.fn(),
}));
vi.mock('@/shared/api/client', () => ({
  default: { post: mocks.post, get: mocks.get },
  setAuthTokens: mocks.setAuthTokens,
  clearAuthTokens: mocks.clearAuthTokens,
}));

import { createDemoSession, fetchCurrentUser, login, logout, register } from './index';

const user = { id: 1, username: 'sales', roles: ['Sales'], permissions: ['sales.orders.read'], is_superuser: false };
const session = { access: 'access-token', token_type: 'bearer', user };

describe('auth API contract', () => {
  beforeEach(() => vi.clearAllMocks());

  it.each([
    ['login', () => login({ username: 'sales', password: 'secret' }), '/api/auth/login', { username: 'sales', password: 'secret' }],
    ['registration', () => register({ username: 'sales', password: 'secret' }), '/api/register', { username: 'sales', password: 'secret' }],
    ['demo', () => createDemoSession('sales'), '/api/demo/session', { persona: 'sales' }],
  ])('creates and remembers a %s session', async (_name, execute, endpoint, payload) => {
    mocks.post.mockResolvedValueOnce({ data: session });
    await expect(execute()).resolves.toEqual(session);
    expect(mocks.post).toHaveBeenCalledWith(endpoint, payload);
    expect(mocks.setAuthTokens).toHaveBeenCalledWith('access-token');
  });

  it('loads the canonical current-user contract', async () => {
    mocks.get.mockResolvedValueOnce({ data: user });
    await expect(fetchCurrentUser()).resolves.toEqual(user);
    expect(mocks.get).toHaveBeenCalledWith('/api/auth/me');
  });

  it('clears memory tokens after logout succeeds or fails', async () => {
    mocks.post.mockResolvedValueOnce({});
    await logout();
    mocks.post.mockRejectedValueOnce(new Error('offline'));
    await expect(logout()).rejects.toThrow('offline');
    expect(mocks.clearAuthTokens).toHaveBeenCalledTimes(2);
  });
});
