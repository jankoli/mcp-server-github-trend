/**
 * Core domain types for the GitHub Trend MCP Server.
 */

export interface RepositoryOwner {
  login: string;
  id: number;
  avatar_url: string;
  html_url: string;
}

export interface Repository {
  id: number;
  node_id: string;
  name: string;
  full_name: string;
  description: string | null;
  html_url: string;
  stargazers_count: number;
  watchers_count: number;
  language: string | null;
  created_at: string;
  updated_at: string;
  pushed_at: string;
  forks_count: number;
  open_issues_count: number;
  topics: string[];
  owner: RepositoryOwner;
  license: { name: string; spdx_id: string } | null;
}

export interface SearchResult {
  total_count: number;
  incomplete_results: boolean;
  items: Repository[];
}

export interface Issue {
  id: number;
  number: number;
  title: string;
  state: string;
  html_url: string;
  user: { login: string };
  created_at: string;
  updated_at: string;
  comments: number;
  body: string | null;
}

export interface Contributor {
  login: string;
  id: number;
  avatar_url: string;
  html_url: string;
  contributions: number;
}

export interface LanguageBreakdown {
  [language: string]: number;
}

export interface RateLimitInfo {
  limit: number;
  remaining: number;
  reset: number;
  used: number;
}

export interface User {
  login: string;
  id: number;
  avatar_url: string;
  html_url: string;
  type: string;
  name?: string;
  company?: string;
  blog?: string;
  location?: string;
  bio?: string;
  public_repos: number;
  followers: number;
  following: number;
  created_at: string;
}

export interface Release {
  id: number;
  tag_name: string;
  name: string | null;
  body: string | null;
  html_url: string;
  published_at: string;
  draft: boolean;
  prerelease: boolean;
  author: { login: string };
}

export interface McpToolDefinition<TInput = unknown, TOutput = unknown> {
  name: string;
  description: string;
  inputSchema: object;
  handler: (args: TInput) => Promise<TOutput>;
}

export interface ServerConfig {
  githubToken?: string;
  apiBaseUrl: string;
  requestTimeoutMs: number;
  maxRetries: number;
  retryDelayMs: number;
  cacheEnabled: boolean;
  cacheTtlMs: number;
  logLevel: 'silent' | 'error' | 'warn' | 'info' | 'debug';
}
