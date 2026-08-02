import type { ServerConfig } from './types.js';

const DEFAULT_CONFIG: ServerConfig = {
  apiBaseUrl: 'https://api.github.com',
  requestTimeoutMs: 30_000,
  maxRetries: 3,
  retryDelayMs: 1000,
  cacheEnabled: true,
  cacheTtlMs: 60_000,
  logLevel: 'info',
};

function parseIntEnv(value: string | undefined, fallback: number): number {
  if (!value) return fallback;
  const parsed = Number(value);
  return Number.isNaN(parsed) ? fallback : parsed;
}

function parseBoolEnv(value: string | undefined, fallback: boolean): boolean {
  if (!value) return fallback;
  return value === '1' || value.toLowerCase() === 'true';
}

export function loadConfig(overrides?: Partial<ServerConfig>): ServerConfig {
  return {
    githubToken: overrides?.githubToken ?? process.env.GITHUB_TOKEN,
    apiBaseUrl: overrides?.apiBaseUrl ?? process.env.GITHUB_API_BASE_URL ?? DEFAULT_CONFIG.apiBaseUrl,
    requestTimeoutMs: overrides?.requestTimeoutMs ?? parseIntEnv(process.env.GITHUB_REQUEST_TIMEOUT_MS, DEFAULT_CONFIG.requestTimeoutMs),
    maxRetries: overrides?.maxRetries ?? parseIntEnv(process.env.GITHUB_MAX_RETRIES, DEFAULT_CONFIG.maxRetries),
    retryDelayMs: overrides?.retryDelayMs ?? parseIntEnv(process.env.GITHUB_RETRY_DELAY_MS, DEFAULT_CONFIG.retryDelayMs),
    cacheEnabled: overrides?.cacheEnabled ?? parseBoolEnv(process.env.GITHUB_CACHE_ENABLED, DEFAULT_CONFIG.cacheEnabled),
    cacheTtlMs: overrides?.cacheTtlMs ?? parseIntEnv(process.env.GITHUB_CACHE_TTL_MS, DEFAULT_CONFIG.cacheTtlMs),
    logLevel: overrides?.logLevel ?? (process.env.LOG_LEVEL as ServerConfig['logLevel']) ?? DEFAULT_CONFIG.logLevel,
  };
}
