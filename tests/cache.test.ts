import { describe, it, expect, beforeEach } from 'vitest';
import { InMemoryCache } from '../src/cache.js';

describe('InMemoryCache', () => {
  let cache: InMemoryCache;

  beforeEach(() => {
    cache = new InMemoryCache(true, 1000);
  });

  it('stores and retrieves values', () => {
    cache.set(['user', '123'], { name: 'test' });
    expect(cache.get(['user', '123'])).toEqual({ name: 'test' });
  });

  it('returns undefined for missing keys', () => {
    expect(cache.get(['missing'])).toBeUndefined();
  });

  it('returns undefined after TTL expires', async () => {
    cache.set(['key'], 'value');
    await new Promise((resolve) => setTimeout(resolve, 1100));
    expect(cache.get(['key'])).toBeUndefined();
  });

  it('does not store values when disabled', () => {
    const disabledCache = new InMemoryCache(false, 1000);
    disabledCache.set(['key'], 'value');
    expect(disabledCache.get(['key'])).toBeUndefined();
  });

  it('clears all entries', () => {
    cache.set(['a'], 1);
    cache.set(['b'], 2);
    cache.clear();
    expect(cache.size()).toBe(0);
  });
});
