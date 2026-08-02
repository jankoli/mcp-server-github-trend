import { z } from 'zod/v4';
import type { GitHubClient } from './github.js';
import * as formatters from './formatters.js';
import { buildTrendingReport, compareRepositories, computeRepoHealth } from './analytics.js';

export function createTools(client: GitHubClient) {
  return [
    {
      name: 'search_repositories',
      description:
        'Search GitHub repositories by keywords with optional language, sort, pagination and ordering filters. Returns a ranked list of matching repositories with star/fork/issue counts.',
      inputSchema: z.object({
        query: z.string().describe('Search keywords or GitHub search qualifiers'),
        language: z.string().optional().describe('Filter by programming language, e.g. typescript, python, rust'),
        sort: z.enum(['stars', 'updated', 'forks']).optional().describe('Sort field'),
        order: z.enum(['desc', 'asc']).optional().describe('Sort order'),
        per_page: z.number().int().min(1).max(100).optional().describe('Number of results per page (1-100)'),
        page: z.number().int().min(1).optional().describe('Page number for pagination'),
      }),
      async handler(args: {
        query: string;
        language?: string;
        sort?: 'stars' | 'updated' | 'forks';
        order?: 'desc' | 'asc';
        per_page?: number;
        page?: number;
      }) {
        const result = await client.searchRepositories(args);
        const items = result.items.map((repo) => formatters.formatRepo(repo)).join('\n\n');
        return {
          content: [
            {
              type: 'text' as const,
              text: `Found ${result.total_count} repositories:\n\n${items}`,
            },
          ],
        };
      },
    },
    {
      name: 'get_repository',
      description: 'Get comprehensive metadata for a single GitHub repository, including description, star/fork counts, language, topics, license and timestamps.',
      inputSchema: z.object({
        owner: z.string().describe('Repository owner (user or organization)'),
        repo: z.string().describe('Repository name'),
      }),
      async handler(args: { owner: string; repo: string }) {
        const repo = await client.getRepository(args.owner, args.repo);
        return {
          content: [{ type: 'text' as const, text: formatters.formatRepo(repo, true) }],
        };
      },
    },
    {
      name: 'get_readme',
      description: 'Fetch the raw README content of a GitHub repository in Markdown format.',
      inputSchema: z.object({
        owner: z.string().describe('Repository owner'),
        repo: z.string().describe('Repository name'),
      }),
      async handler(args: { owner: string; repo: string }) {
        const content = await client.getReadme(args.owner, args.repo);
        return {
          content: [{ type: 'text' as const, text: content }],
        };
      },
    },
    {
      name: 'get_user_repositories',
      description: 'List public repositories owned by a GitHub user or organization, sorted by most recently updated.',
      inputSchema: z.object({
        username: z.string().describe('GitHub username or organization name'),
        per_page: z.number().int().min(1).max(100).optional().describe('Number of results per page (1-100)'),
        page: z.number().int().min(1).optional().describe('Page number for pagination'),
      }),
      async handler(args: { username: string; per_page?: number; page?: number }) {
        const repos = await client.getUserRepositories(args.username, args.per_page, args.page);
        const items = repos.map((repo) => formatters.formatRepo(repo)).join('\n\n');
        return {
          content: [{ type: 'text' as const, text: `Found ${repos.length} repositories:\n\n${items}` }],
        };
      },
    },
    {
      name: 'get_trending_repositories',
      description:
        'Discover recently created popular repositories on GitHub. The official GitHub Trending tab was discontinued in 2022; this tool uses the GitHub Search API with creation-date qualifiers to surface the fastest-growing new repositories.',
      inputSchema: z.object({
        language: z.string().optional().describe('Filter by programming language'),
        since: z.enum(['daily', 'weekly', 'monthly']).optional().describe('Time window for "recently created"'),
        per_page: z.number().int().min(1).max(100).optional().describe('Number of results per page (1-100)'),
        page: z.number().int().min(1).optional().describe('Page number for pagination'),
      }),
      async handler(args: {
        language?: string;
        since?: 'daily' | 'weekly' | 'monthly';
        per_page?: number;
        page?: number;
      }) {
        const result = await client.getTrendingRepositories(args);
        const items = result.items.map((repo) => formatters.formatRepo(repo)).join('\n\n');
        return {
          content: [
            {
              type: 'text' as const,
              text: `Found ${result.total_count} trending repositories:\n\n${items}`,
            },
          ],
        };
      },
    },
    {
      name: 'get_repository_languages',
      description: 'Get the language composition of a repository as percentages and byte counts.',
      inputSchema: z.object({
        owner: z.string().describe('Repository owner'),
        repo: z.string().describe('Repository name'),
      }),
      async handler(args: { owner: string; repo: string }) {
        const languages = await client.getRepositoryLanguages(args.owner, args.repo);
        return {
          content: [{ type: 'text' as const, text: formatters.formatLanguageBreakdown(languages) }],
        };
      },
    },
    {
      name: 'get_repository_contributors',
      description: 'List the top contributors of a repository with their contribution counts.',
      inputSchema: z.object({
        owner: z.string().describe('Repository owner'),
        repo: z.string().describe('Repository name'),
        per_page: z.number().int().min(1).max(100).optional().describe('Number of contributors to return (1-100)'),
      }),
      async handler(args: { owner: string; repo: string; per_page?: number }) {
        const contributors = await client.getRepositoryContributors(args.owner, args.repo, args.per_page);
        return {
          content: [{ type: 'text' as const, text: formatters.formatContributors(contributors) }],
        };
      },
    },
    {
      name: 'search_issues',
      description:
        'Search issues and pull requests across GitHub. Useful for finding popular feature requests, bugs, or good first issues in a language or ecosystem.',
      inputSchema: z.object({
        query: z.string().describe('Search keywords or GitHub search qualifiers'),
        language: z.string().optional().describe('Filter by programming language'),
        state: z.enum(['open', 'closed', 'all']).optional().describe('Issue state filter'),
        sort: z.enum(['created', 'updated', 'comments']).optional().describe('Sort field'),
        order: z.enum(['desc', 'asc']).optional().describe('Sort order'),
        per_page: z.number().int().min(1).max(100).optional().describe('Number of results per page (1-100)'),
        page: z.number().int().min(1).optional().describe('Page number for pagination'),
      }),
      async handler(args: {
        query: string;
        language?: string;
        state?: 'open' | 'closed' | 'all';
        sort?: 'created' | 'updated' | 'comments';
        order?: 'desc' | 'asc';
        per_page?: number;
        page?: number;
      }) {
        const result = await client.searchIssues(args);
        return {
          content: [{ type: 'text' as const, text: formatters.formatIssues(result) }],
        };
      },
    },
    {
      name: 'get_repository_health',
      description:
        'Analyze the overall health of a GitHub repository by combining metadata, language data, and contributor activity into a single score with actionable suggestions.',
      inputSchema: z.object({
        owner: z.string().describe('Repository owner'),
        repo: z.string().describe('Repository name'),
      }),
      async handler(args: { owner: string; repo: string }) {
        const [repo, languages, contributors] = await Promise.all([
          client.getRepository(args.owner, args.repo),
          client.getRepositoryLanguages(args.owner, args.repo),
          client.getRepositoryContributors(args.owner, args.repo, 30),
        ]);
        const health = computeRepoHealth(repo, languages, contributors);
        return {
          content: [{ type: 'text' as const, text: formatters.formatHealth(health) }],
        };
      },
    },
    {
      name: 'compare_repositories',
      description:
        'Compare multiple GitHub repositories side-by-side using a composite scoring model based on stars, forks, maintenance recency, and community signals.',
      inputSchema: z.object({
        repos: z
          .array(z.string().regex(/^[\w.-]+\/[\w.-]+$/))
          .min(2)
          .max(10)
          .describe('List of repositories in "owner/repo" format'),
      }),
      async handler(args: { repos: string[] }) {
        const repos = await Promise.all(args.repos.map((fullName) => {
          const [owner, repo] = fullName.split('/');
          return client.getRepository(owner, repo);
        }));
        const comparison = compareRepositories(repos);
        return {
          content: [{ type: 'text' as const, text: formatters.formatComparison(comparison) }],
        };
      },
    },
    {
      name: 'get_trending_report',
      description:
        'Generate an aggregated report of recently created popular repositories, including total stars, language distribution, and trending topics.',
      inputSchema: z.object({
        language: z.string().optional().describe('Filter by programming language'),
        since: z.enum(['daily', 'weekly', 'monthly']).optional().describe('Time window'),
        per_page: z.number().int().min(1).max(100).optional().describe('Number of repositories to analyze'),
      }),
      async handler(args: { language?: string; since?: 'daily' | 'weekly' | 'monthly'; per_page?: number }) {
        const result = await client.getTrendingRepositories(args);
        const report = buildTrendingReport(result.items);
        return {
          content: [{ type: 'text' as const, text: formatters.formatTrendingReport(report) }],
        };
      },
    },
    {
      name: 'get_user_profile',
      description: 'Get public profile information for a GitHub user or organization.',
      inputSchema: z.object({
        username: z.string().describe('GitHub username or organization name'),
      }),
      async handler(args: { username: string }) {
        const user = await client.getUser(args.username);
        return {
          content: [{ type: 'text' as const, text: formatters.formatUser(user) }],
        };
      },
    },
    {
      name: 'search_users',
      description: 'Search GitHub users and organizations by keywords, with sorting by followers, repositories, or join date.',
      inputSchema: z.object({
        query: z.string().describe('Search keywords or GitHub search qualifiers'),
        sort: z.enum(['followers', 'repositories', 'joined']).optional().describe('Sort field'),
        order: z.enum(['desc', 'asc']).optional().describe('Sort order'),
        per_page: z.number().int().min(1).max(100).optional(),
        page: z.number().int().min(1).optional(),
      }),
      async handler(args: {
        query: string;
        sort?: 'followers' | 'repositories' | 'joined';
        order?: 'desc' | 'asc';
        per_page?: number;
        page?: number;
      }) {
        const result = await client.searchUsers(args);
        return {
          content: [{ type: 'text' as const, text: formatters.formatUsers(result) }],
        };
      },
    },
    {
      name: 'get_repository_releases',
      description: 'List recent releases of a GitHub repository, including tag names, release notes, and prerelease flags.',
      inputSchema: z.object({
        owner: z.string().describe('Repository owner'),
        repo: z.string().describe('Repository name'),
        per_page: z.number().int().min(1).max(100).optional().describe('Number of releases to return'),
      }),
      async handler(args: { owner: string; repo: string; per_page?: number }) {
        const releases = await client.getRepositoryReleases(args.owner, args.repo, args.per_page);
        return {
          content: [{ type: 'text' as const, text: formatters.formatReleases(releases) }],
        };
      },
    },
    {
      name: 'get_rate_limit',
      description: 'Check the current GitHub API rate limit status for the configured token.',
      inputSchema: z.object({}),
      async handler() {
        const rateLimit = await client.getRateLimit();
        return {
          content: [{ type: 'text' as const, text: formatters.formatRateLimit(rateLimit) }],
        };
      },
    },
  ];
}

export type Tool = ReturnType<typeof createTools>[number];
