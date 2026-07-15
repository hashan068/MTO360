import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock('@/shared/api/client', () => ({ default: { get: mocks.get } }));

import { qualityApi } from './qualityApi';

describe('quality API authentication boundary and chart contracts', () => {
  beforeEach(() => vi.clearAllMocks());

  it('loads personal assignments through the shared authenticated client', async () => {
    mocks.get.mockResolvedValueOnce({ data: [{ id: 7 }] });

    await expect(qualityApi.getMyInspections()).resolves.toEqual([{ id: 7 }]);
    expect(mocks.get).toHaveBeenCalledWith('/api/quality/inspections/my-assignments');
  });

  it('normalizes malformed trend payloads to an empty chart series', async () => {
    mocks.get.mockResolvedValueOnce({ data: { defect_breakdown: {} } });

    await expect(qualityApi.getTrend('fpy')).resolves.toEqual([]);
  });

  it('keeps only finite, dated trend points', async () => {
    mocks.get.mockResolvedValueOnce({ data: [
      { period: 'week', date: '2026-07-15T00:00:00Z', value: '94.2' },
      { period: 'week', value: 20 },
      null,
    ] });

    await expect(qualityApi.getTrend('fpy', 4)).resolves.toEqual([
      { period: 'week', date: '2026-07-15T00:00:00Z', value: 94.2 },
    ]);
    expect(mocks.get).toHaveBeenCalledWith('/api/quality/analytics/trends/fpy', {
      params: { period: 'weekly', weeks_back: 4 },
    });
  });
});
