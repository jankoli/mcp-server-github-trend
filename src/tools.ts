import { z } from 'zod/v4';
import * as github from './github.js';

function formatRepo(repo: github.Repository, detailed = false): string {
  const lines = [
    `📦 ${repo.full_name}`,
    `⭐ Stars: ${repo.stargazers_count} | 🍴 Forks: ${repo.forks_count} | 🐛 Open issues: ${repo.open_issues_count}`,
    `🔗 ${repo.html_url}`,
  ];
  if (repo.description) lines.push(`📝 ${repo.description}`);
  if (repo.language) lines.push(`🏷️ Language: ${repo.language}`);
  if (detailed) {
    lines.push(`📅 Created: ${repo.created_at}`);
    lines.push(`🔄 Updated: ${repo.updated_at}`);
  }
  return lines.join('\n');
}

export const searchRepositoriesTool = {
  name: 'search_repositories',
  description: 'Search GitHub repositories by keywords with optional language and sort filters.',
  inputSchema: z.object({
    query: z.string().describe('Search keywords'),
    language: z.string().optional().describe('Filter by programming language, e.g. typescript, python'),
    sort: z.enum(['stars', 'updated', 'forks']).optional().describe('Sort field'),
    order: z.enum(['desc', 'asc']).optional().describe('Sort order'),
    per_page: z.number().int().min(1).max(100).optional().describe('Number of results (1-100)'),
  }),
  async handler(args: {
    query: string;
    language?: string;
    sort?: 'stars' | 'updated' | 'forks';
    order?: 'desc' | 'asc';
    per_page?: number;
  }) {
    const result = await github.searchRepositories(args);
    const items = result.items.map((repo) => formatRepo(repo)).join('\n\n');
    return {
      content: [{ type: 'text' as const, text: `Found ${result.total_count} repositories:\n\n${items}` }],
    };
  },
};

export const getRepositoryTool = {
  name: 'get_repository',
  description: 'Get detailed information about a GitHub repository.',
  inputSchema: z.object({
    owner: z.string().describe('Repository owner'),
    repo: z.string().describe('Repository name'),
  }),
  async handler(args: { owner: string; repo: string }) {
    const repo = await github.getRepository(args.owner, args.repo);
    return {
      content: [{ type: 'text' as const, text: formatRepo(repo, true) }],
    };
  },
};

export const getReadmeTool = {
  name: 'get_readme',
  description: 'Fetch the README content of a GitHub repository.',
  inputSchema: z.object({
    owner: z.string().describe('Repository owner'),
    repo: z.string().describe('Repository name'),
  }),
  async handler(args: { owner: string; repo: string }) {
    const content = await github.getReadme(args.owner, args.repo);
    return {
      content: [{ type: 'text' as const, text: content }],
    };
  },
};

export const getUserRepositoriesTool = {
  name: 'get_user_repositories',
  description: 'List recent repositories owned by a GitHub user or organization.',
  inputSchema: z.object({
    username: z.string().describe('GitHub username or organization'),
    per_page: z.number().int().min(1).max(100).optional().describe('Number of results (1-100)'),
  }),
  async handler(args: { username: string; per_page?: number }) {
    const repos = await github.getUserRepositories(args.username, args.per_page);
    const items = repos.map((repo) => formatRepo(repo)).join('\n\n');
    return {
      content: [{ type: 'text' as const, text: `Found ${repos.length} repositories:\n\n${items}` }],
    };
  },
};

export const getTrendingRepositoriesTool = {
  name: 'get_trending_repositories',
  description:
    'Discover recently created popular repositories on GitHub. The official GitHub Trending tab was discontinued in 2022; this tool uses the GitHub Search API to find repositories created recently with the highest stars.',
  inputSchema: z.object({
    language: z.string().optional().describe('Filter by programming language'),
    since: z.enum(['daily', 'weekly', 'monthly']).optional().describe('Time window'),
    per_page: z.number().int().min(1).max(100).optional().describe('Number of results (1-100)'),
  }),
  async handler(args: { language?: string; since?: 'daily' | 'weekly' | 'monthly'; per_page?: number }) {
    const result = await github.getTrendingRepositories(args);
    const items = result.items.map((repo) => formatRepo(repo)).join('\n\n');
    return {
      content: [
        {
          type: 'text' as const,
          text: `Found ${result.total_count} trending repositories:\n\n${items}`,
        },
      ],
    };
  },
};
