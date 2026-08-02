import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { loadConfig } from '../src/config.js';

describe('loadConfig', () => {
  const originalEnv = process.env;

  beforeEach(() => {
    process.env = { ...originalEnv };
    delete process.env.GITHUB_TOKEN;
    delete process.env.GITHUB_CACHE_ENABLED;
    delete process.env.GITHUB_MAX_RETRIES;
    delete process.env.LOG_LEVEL;
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('loads default config when no env vars are set', () => {
    const config = loadConfig();
    expect(config.githubToken).toBeUndefined();
    expect(config.cacheEnabled).toBe(true);
    expect(config.maxRetries).toBe(3);
    expect(config.logLevel).toBe('info');
  });

  it('respects environment variables', () => {
    process.env.GITHUB_TOKEN = 'test-token';
    process.env.GITHUB_CACHE_ENABLED = 'false';
    process.env.GITHUB_MAX_RETRIES = '5';
    process.env.LOG_LEVEL = 'debug';

    const config = loadConfig();
    expect(config.githubToken).toBe('test-token');
    expect(config.cacheEnabled).toBe(false);
    expect(config.maxRetries).toBe(5);
    expect(config.logLevel).toBe('debug');
  });

  it('overrides defaults with provided values', () => {
    const config = loadConfig({ githubToken: 'override-token', cacheEnabled: false });
    expect(config.githubToken).toBe('override-token');
    expect(config.cacheEnabled).toBe(false);
  });
});
