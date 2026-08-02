import type {
  Contributor,
  Issue,
  LanguageBreakdown,
  RateLimitInfo,
  Release,
  Repository,
  SearchResult,
  ServerConfig,
  User,
} from './types.js';
import { InMemoryCache } from './cache.js';
import { Logger } from './logger.js';

const DEFAULT_PER_PAGE = 10;
const MAX_PER_PAGE = 100;

export class GitHubClient {
  private cache: InMemoryCache;
  private logger: Logger;

  constructor(private config: ServerConfig) {
    this.cache = new InMemoryCache(config.cacheEnabled, config.cacheTtlMs);
    this.logger = new Logger(config.logLevel);
  }

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      Accept: 'application/vnd.github.v3+json',
      'User-Agent': 'mcp-server-github-trend/1.1.0',
    };
    if (this.config.githubToken) {
      headers.Authorization = `Bearer ${this.config.githubToken}`;
    }
    return headers;
  }

  private async sleep(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  private async fetchWithRetry<T>(url: string, init?: RequestInit): Promise<T> {
    let lastError: Error | undefined;

    for (let attempt = 0; attempt <= this.config.maxRetries; attempt++) {
      try {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), this.config.requestTimeoutMs);

        const response = await fetch(url, {
          ...init,
          headers: { ...this.getHeaders(), ...(init?.headers || {}) },
          signal: controller.signal,
        });
        clearTimeout(timeout);

        if (response.status === 429 || response.status >= 500) {
          const body = await response.text();
          this.logger.warn(`GitHub API transient error`, { status: response.status, attempt });
          throw new Error(`GitHub API error: ${response.status} ${response.statusText} - ${body}`);
        }

        if (!response.ok) {
          const body = await response.text();
          throw new Error(`GitHub API error: ${response.status} ${response.statusText} - ${body}`);
        }

        return (await response.json()) as T;
      } catch (error) {
        lastError = error instanceof Error ? error : new Error(String(error));
        if (attempt < this.config.maxRetries) {
          const delay = this.config.retryDelayMs * 2 ** attempt;
          this.logger.warn(`Retrying GitHub API request`, { attempt, delayMs: delay, error: lastError.message });
          await this.sleep(delay);
        }
      }
    }

    throw lastError ?? new Error('Unknown GitHub API error');
  }

  private async cachedFetch<T>(cacheKey: string[], url: string, init?: RequestInit): Promise<T> {
    const cached = this.cache.get<T>(cacheKey);
    if (cached !== undefined) {
      this.logger.debug('Cache hit', { key: cacheKey.join('::') });
      return cached;
    }

    const result = await this.fetchWithRetry<T>(url, init);
    this.cache.set(cacheKey, result);
    return result;
  }

  private buildUrl(path: string, searchParams?: URLSearchParams): string {
    const query = searchParams ? `?${searchParams.toString()}` : '';
    return path.startsWith('http') ? `${path}${query}` : `${this.config.apiBaseUrl}${path}${query}`;
  }

  private clampPerPage(perPage?: number): number {
    return Math.min(Math.max(perPage ?? DEFAULT_PER_PAGE, 1), MAX_PER_PAGE);
  }

  async searchRepositories(params: {
    query: string;
    language?: string;
    sort?: 'stars' | 'updated' | 'forks';
    order?: 'desc' | 'asc';
    per_page?: number;
    page?: number;
  }): Promise<SearchResult> {
    const q = params.language ? `${params.query} language:${params.language}` : params.query;
    const searchParams = new URLSearchParams({
      q,
      sort: params.sort ?? 'stars',
      order: params.order ?? 'desc',
      per_page: String(this.clampPerPage(params.per_page)),
      page: String(Math.max(params.page ?? 1, 1)),
    });
    return this.cachedFetch(
      ['search', 'repositories', q, searchParams.toString()],
      this.buildUrl('/search/repositories', searchParams)
    );
  }

  async getRepository(owner: string, repo: string): Promise<Repository> {
    return this.cachedFetch(
      ['repository', owner, repo],
      this.buildUrl(`/repos/${owner}/${repo}`)
    );
  }

  async getReadme(owner: string, repo: string): Promise<string> {
    const cacheKey = ['readme', owner, repo];
    const cached = this.cache.get<string>(cacheKey);
    if (cached !== undefined) return cached;

    const response = await fetch(this.buildUrl(`/repos/${owner}/${repo}/readme`), {
      headers: { ...this.getHeaders(), Accept: 'application/vnd.github.v3.raw' },
    });
    if (!response.ok) {
      const body = await response.text();
      throw new Error(`GitHub API error: ${response.status} ${response.statusText} - ${body}`);
    }
    const text = await response.text();
    this.cache.set(cacheKey, text);
    return text;
  }

  async getUserRepositories(username: string, per_page?: number, page?: number): Promise<Repository[]> {
    const searchParams = new URLSearchParams({
      per_page: String(this.clampPerPage(per_page)),
      page: String(Math.max(page ?? 1, 1)),
      sort: 'updated',
    });
    return this.cachedFetch(
      ['users', username, 'repos', searchParams.toString()],
      this.buildUrl(`/users/${username}/repos`, searchParams)
    );
  }

  async getTrendingRepositories(params: {
    language?: string;
    since?: 'daily' | 'weekly' | 'monthly';
    per_page?: number;
    page?: number;
  }): Promise<SearchResult> {
    const sinceMap = {
      daily: `created:>=${getDateOffset(1)}`,
      weekly: `created:>=${getDateOffset(7)}`,
      monthly: `created:>=${getDateOffset(30)}`,
    };
    const sinceQuery = sinceMap[params.since ?? 'weekly'];
    const languageQuery = params.language ? ` language:${params.language}` : '';
    const q = `${sinceQuery}${languageQuery}`;
    const searchParams = new URLSearchParams({
      q,
      sort: 'stars',
      order: 'desc',
      per_page: String(this.clampPerPage(params.per_page)),
      page: String(Math.max(params.page ?? 1, 1)),
    });
    return this.cachedFetch(
      ['trending', q, searchParams.toString()],
      this.buildUrl('/search/repositories', searchParams)
    );
  }

  async getRepositoryLanguages(owner: string, repo: string): Promise<LanguageBreakdown> {
    return this.cachedFetch(
      ['languages', owner, repo],
      this.buildUrl(`/repos/${owner}/${repo}/languages`)
    );
  }

  async getRepositoryContributors(owner: string, repo: string, per_page?: number): Promise<Contributor[]> {
    const searchParams = new URLSearchParams({
      per_page: String(this.clampPerPage(per_page)),
    });
    return this.cachedFetch(
      ['contributors', owner, repo, searchParams.toString()],
      this.buildUrl(`/repos/${owner}/${repo}/contributors`, searchParams)
    );
  }

  async searchIssues(params: {
    query: string;
    language?: string;
    state?: 'open' | 'closed' | 'all';
    sort?: 'created' | 'updated' | 'comments';
    order?: 'desc' | 'asc';
    per_page?: number;
    page?: number;
  }): Promise<{ total_count: number; incomplete_results: boolean; items: Issue[] }> {
    let q = params.query;
    if (params.language) q += ` language:${params.language}`;
    if (params.state && params.state !== 'all') q += ` state:${params.state}`;

    const searchParams = new URLSearchParams({
      q,
      sort: params.sort ?? 'created',
      order: params.order ?? 'desc',
      per_page: String(this.clampPerPage(params.per_page)),
      page: String(Math.max(params.page ?? 1, 1)),
    });
    return this.cachedFetch(
      ['search', 'issues', q, searchParams.toString()],
      this.buildUrl('/search/issues', searchParams)
    );
  }

  async getRateLimit(): Promise<RateLimitInfo> {
    return this.cachedFetch(
      ['rate_limit'],
      this.buildUrl('/rate_limit')
    );
  }

  async getUser(username: string): Promise<User> {
    return this.cachedFetch(
      ['users', username],
      this.buildUrl(`/users/${username}`)
    );
  }

  async searchUsers(params: {
    query: string;
    sort?: 'followers' | 'repositories' | 'joined';
    order?: 'desc' | 'asc';
    per_page?: number;
    page?: number;
  }): Promise<{ total_count: number; incomplete_results: boolean; items: User[] }> {
    const searchParams = new URLSearchParams({
      q: params.query,
      sort: params.sort ?? 'followers',
      order: params.order ?? 'desc',
      per_page: String(this.clampPerPage(params.per_page)),
      page: String(Math.max(params.page ?? 1, 1)),
    });
    return this.cachedFetch(
      ['search', 'users', params.query, searchParams.toString()],
      this.buildUrl('/search/users', searchParams)
    );
  }

  async getRepositoryReleases(owner: string, repo: string, per_page?: number): Promise<Release[]> {
    const searchParams = new URLSearchParams({
      per_page: String(this.clampPerPage(per_page)),
    });
    return this.cachedFetch(
      ['releases', owner, repo, searchParams.toString()],
      this.buildUrl(`/repos/${owner}/${repo}/releases`, searchParams)
    );
  }

  getCacheSize(): number {
    return this.cache.size();
  }

  clearCache(): void {
    this.cache.clear();
  }
}

function getDateOffset(days: number): string {
  const date = new Date();
  date.setDate(date.getDate() - days);
  return date.toISOString().split('T')[0];
}
