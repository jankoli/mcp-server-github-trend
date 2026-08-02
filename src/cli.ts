#!/usr/bin/env node
import { loadConfig } from './config.js';
import { GitHubClient } from './github.js';
import * as formatters from './formatters.js';
import { buildTrendingReport, compareRepositories, computeRepoHealth } from './analytics.js';

function printUsage(): void {
  console.log(`
mcp-server-github-trend CLI

Usage:
  mcp-server-github-trend <command> [options]

Commands:
  search <query>              Search repositories
  repo <owner/repo>           Get repository metadata
  readme <owner/repo>         Fetch README content
  trend [--since]             Trending repositories report
  health <owner/repo>         Repository health analysis
  compare <owner/repo>...     Compare repositories
  languages <owner/repo>      Language breakdown
  contributors <owner/repo>   Top contributors
  issues <query>              Search issues
  user <username>             User profile
  users <query>               Search users
  releases <owner/repo>       List releases
  rate-limit                  Show API rate limit
  serve                       Run MCP server (default when no command)

Global options:
  --json                      Output raw JSON
  --language <lang>           Filter by programming language
  --since <daily|weekly|monthly>  Trending time window (default: weekly)
  --limit <n>                 Limit results (default: 10, max: 100)
  --state <open|closed|all>   Issue state filter
  --sort <field>              Sort field
  --help                      Show this help
`);
}

function parseArgs(argv: string[]) {
  const args = argv.slice(2);
  const options: Record<string, string | boolean> = {};
  const positional: string[] = [];

  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg.startsWith('--')) {
      const key = arg.slice(2);
      const next = args[i + 1];
      if (next && !next.startsWith('--')) {
        options[key] = next;
        i++;
      } else {
        options[key] = true;
      }
    } else {
      positional.push(arg);
    }
  }
  return { command: positional[0] ?? 'serve', positional: positional.slice(1), options };
}

function parseRepo(fullName: string): [string, string] {
  const parts = fullName.split('/');
  if (parts.length !== 2) {
    throw new Error(`Invalid repository format "${fullName}". Expected "owner/repo".`);
  }
  return [parts[0], parts[1]];
}

function parseLimit(options: Record<string, string | boolean>, fallback = 10): number {
  const raw = options.limit;
  const n = typeof raw === 'string' ? Number(raw) : fallback;
  return Number.isNaN(n) ? fallback : Math.min(Math.max(n, 1), 100);
}

function output(data: unknown, asJson: boolean): void {
  if (asJson) {
    console.log(JSON.stringify(data, null, 2));
  } else if (typeof data === 'string') {
    console.log(data);
  } else {
    console.log(JSON.stringify(data, null, 2));
  }
}

export async function main(): Promise<void> {
  const { command, positional, options } = parseArgs(process.argv);
  const asJson = options.json === true;

  if (options.help || command === 'help') {
    printUsage();
    return;
  }

  const config = loadConfig();
  const client = new GitHubClient(config);

  switch (command) {
    case 'search': {
      const query = positional.join(' ') || (options.query as string);
      if (!query) throw new Error('search requires a query');
      const result = await client.searchRepositories({
        query,
        language: options.language as string | undefined,
        sort: (options.sort as 'stars' | 'updated' | 'forks') ?? 'stars',
        per_page: parseLimit(options),
      });
      output(asJson ? result : result.items.map((r) => formatters.formatRepo(r)).join('\n\n'), asJson);
      break;
    }
    case 'repo': {
      const [owner, repo] = parseRepo(positional[0] ?? '');
      const data = await client.getRepository(owner, repo);
      output(asJson ? data : formatters.formatRepo(data, true), asJson);
      break;
    }
    case 'readme': {
      const [owner, repo] = parseRepo(positional[0] ?? '');
      const data = await client.getReadme(owner, repo);
      output(data, asJson);
      break;
    }
    case 'trend': {
      const result = await client.getTrendingRepositories({
        language: options.language as string | undefined,
        since: (options.since as 'daily' | 'weekly' | 'monthly') ?? 'weekly',
        per_page: parseLimit(options, 30),
      });
      const report = buildTrendingReport(result.items);
      output(asJson ? report : formatters.formatTrendingReport(report), asJson);
      break;
    }
    case 'health': {
      const [owner, repo] = parseRepo(positional[0] ?? '');
      const [repoData, languages, contributors] = await Promise.all([
        client.getRepository(owner, repo),
        client.getRepositoryLanguages(owner, repo),
        client.getRepositoryContributors(owner, repo, 30),
      ]);
      const health = computeRepoHealth(repoData, languages, contributors);
      output(asJson ? health : formatters.formatHealth(health), asJson);
      break;
    }
    case 'compare': {
      if (positional.length < 2) throw new Error('compare requires at least 2 repositories');
      const repos = await Promise.all(positional.map((fullName) => {
        const [owner, repo] = parseRepo(fullName);
        return client.getRepository(owner, repo);
      }));
      const comparison = compareRepositories(repos);
      output(asJson ? comparison : formatters.formatComparison(comparison), asJson);
      break;
    }
    case 'languages': {
      const [owner, repo] = parseRepo(positional[0] ?? '');
      const data = await client.getRepositoryLanguages(owner, repo);
      output(asJson ? data : formatters.formatLanguageBreakdown(data), asJson);
      break;
    }
    case 'contributors': {
      const [owner, repo] = parseRepo(positional[0] ?? '');
      const data = await client.getRepositoryContributors(owner, repo, parseLimit(options));
      output(asJson ? data : formatters.formatContributors(data), asJson);
      break;
    }
    case 'issues': {
      const query = positional.join(' ') || (options.query as string);
      if (!query) throw new Error('issues requires a query');
      const result = await client.searchIssues({
        query,
        language: options.language as string | undefined,
        state: (options.state as 'open' | 'closed' | 'all') ?? 'open',
        per_page: parseLimit(options),
      });
      output(asJson ? result : formatters.formatIssues(result), asJson);
      break;
    }
    case 'user': {
      const username = positional[0] ?? '';
      const data = await client.getUser(username);
      output(asJson ? data : formatters.formatUser(data), asJson);
      break;
    }
    case 'users': {
      const query = positional.join(' ') || (options.query as string);
      if (!query) throw new Error('users requires a query');
      const result = await client.searchUsers({
        query,
        sort: (options.sort as 'followers' | 'repositories' | 'joined') ?? 'followers',
        per_page: parseLimit(options),
      });
      output(asJson ? result : formatters.formatUsers(result), asJson);
      break;
    }
    case 'releases': {
      const [owner, repo] = parseRepo(positional[0] ?? '');
      const data = await client.getRepositoryReleases(owner, repo, parseLimit(options));
      output(asJson ? data : formatters.formatReleases(data), asJson);
      break;
    }
    case 'rate-limit':
    case 'rate_limit':
    case 'ratelimit': {
      const data = await client.getRateLimit();
      output(asJson ? data : formatters.formatRateLimit(data), asJson);
      break;
    }
    case 'serve': {
      const { main } = await import('./index.js');
      await main();
      break;
    }
    default:
      throw new Error(`Unknown command: ${command}`);
  }
}

main().catch((error) => {
  console.error('Error:', error instanceof Error ? error.message : String(error));
  process.exit(1);
});
