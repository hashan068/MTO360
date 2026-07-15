import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock('@/shared/api/client', () => ({ default: { get: mocks.get } }));

import { manufacturingApi } from './manufacturingApi';

describe('manufacturing analytics API contracts', () => {
  beforeEach(() => vi.clearAllMocks());

  it('uses the shared authenticated client for bottlenecks', async () => {
    const rows = [{ work_center_id: 1, work_center_name: 'Assembly' }];
    mocks.get.mockResolvedValueOnce({ data: rows });

    await expect(manufacturingApi.analytics.getBottlenecks(5)).resolves.toEqual(rows);
    expect(mocks.get).toHaveBeenCalledWith('/api/manufacturing/analytics/bottlenecks', {
      params: { limit: 5 },
    });
  });

  it.each([
    ['getBottlenecks', () => manufacturingApi.analytics.getBottlenecks()],
    ['getUtilization', () => manufacturingApi.analytics.getUtilization({ start_date: '2026-07-01', end_date: '2026-07-15' })],
    ['getOperationPerformance', () => manufacturingApi.analytics.getOperationPerformance({})],
    ['getCycleTimes', () => manufacturingApi.analytics.getCycleTimes({})],
  ])('normalizes non-array %s responses', async (_name, request) => {
    mocks.get.mockResolvedValueOnce({ data: { detail: 'unexpected payload' } });
    await expect(request()).resolves.toEqual([]);
  });
});
