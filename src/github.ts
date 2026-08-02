const GITHUB_API_BASE = 'https://api.github.com';
const DEFAULT_PER_PAGE = 10;
const MAX_PER_PAGE = 100;

export interface Repository {
  id: number;
  name: string;
  full_name: string;
  description: string | null;
  html_url: string;
  stargazers_count: number;
  language: string | null;
  created_at: string;
  updated_at: string;
  pushed_at: string;
  forks_count: number;
  open_issues_count: number;
  owner: { login: string };
}

export interface SearchResult {
  total_count: number;
  items: Repository[];
}

function getHeaders(): Record<string, string> {
  const headers: Record<string, string> = {
    Accept: 'application/vnd.github.v3+json',
    'User-Agent': 'mcp-server-github-trend',
  };
  const token = process.env.GITHUB_TOKEN;
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

async function githubFetch<T>(path: string): Promise<T> {
  const url = path.startsWith('http') ? path : `${GITHUB_API_BASE}${path}`;
  const response = await fetch(url, { headers: getHeaders() });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`GitHub API error: ${response.status} ${response.statusText} - ${body}`);
  }
  return response.json() as T;
}

function clampPerPage(perPage?: number): number {
  return Math.min(Math.max(perPage ?? DEFAULT_PER_PAGE, 1), MAX_PER_PAGE);
}

export async function searchRepositories(params: {
  query: string;
  language?: string;
  sort?: 'stars' | 'updated' | 'forks';
  order?: 'desc' | 'asc';
  per_page?: number;
}): Promise<SearchResult> {
  const q = params.language ? `${params.query} language:${params.language}` : params.query;
  const searchParams = new URLSearchParams({
    q,
    sort: params.sort ?? 'stars',
    order: params.order ?? 'desc',
    per_page: String(clampPerPage(params.per_page)),
  });
  return githubFetch<SearchResult>(`/search/repositories?${searchParams.toString()}`);
}

export async function getRepository(owner: string, repo: string): Promise<Repository> {
  return githubFetch<Repository>(`/repos/${owner}/${repo}`);
}

export async function getReadme(owner: string, repo: string): Promise<string> {
  const response = await fetch(`${GITHUB_API_BASE}/repos/${owner}/${repo}/readme`, {
    headers: {
      ...getHeaders(),
      Accept: 'application/vnd.github.v3.raw',
    },
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`GitHub API error: ${response.status} ${response.statusText} - ${body}`);
  }
  return response.text();
}

export async function getUserRepositories(
  username: string,
  per_page?: number
): Promise<Repository[]> {
  const searchParams = new URLSearchParams({
    per_page: String(clampPerPage(per_page)),
    sort: 'updated',
  });
  return githubFetch<Repository[]>(`/users/${username}/repos?${searchParams.toString()}`);
}

export async function getTrendingRepositories(params: {
  language?: string;
  since?: 'daily' | 'weekly' | 'monthly';
  per_page?: number;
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
    per_page: String(clampPerPage(params.per_page)),
  });
  return githubFetch<SearchResult>(`/search/repositories?${searchParams.toString()}`);
}

function getDateOffset(days: number): string {
  const date = new Date();
  date.setDate(date.getDate() - days);
  return date.toISOString().split('T')[0];
}
