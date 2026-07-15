import { AxiosError } from 'axios';
import { describe, expect, it } from 'vitest';
import { shouldRetryQuery } from './App';

function httpError(status: number) {
  return new AxiosError(
    'request failed',
    String(status),
    undefined,
    undefined,
    { status, statusText: 'Error', data: {}, headers: {}, config: { headers: {} } } as never,
  );
}

describe('query retry policy', () => {
  it('never repeats authorization or other client errors', () => {
    expect(shouldRetryQuery(0, httpError(401))).toBe(false);
    expect(shouldRetryQuery(0, httpError(403))).toBe(false);
    expect(shouldRetryQuery(0, httpError(404))).toBe(false);
  });

  it('retries a network or server failure only once', () => {
    expect(shouldRetryQuery(0, new Error('offline'))).toBe(true);
    expect(shouldRetryQuery(1, new Error('offline'))).toBe(false);
    expect(shouldRetryQuery(0, httpError(500))).toBe(true);
    expect(shouldRetryQuery(1, httpError(500))).toBe(false);
  });
});
