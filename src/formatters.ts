import type { Contributor, Issue, LanguageBreakdown, RateLimitInfo, Repository } from './types.js';

function formatNumber(n: number): string {
  return n.toLocaleString('en-US');
}

export function formatRepo(repo: Repository, detailed = false): string {
  const lines = [
    `${repo.full_name}`,
    `  Stars: ${formatNumber(repo.stargazers_count)} | Forks: ${formatNumber(repo.forks_count)} | Issues: ${formatNumber(repo.open_issues_count)}`,
    `  URL: ${repo.html_url}`,
  ];
  if (repo.description) lines.push(`  Description: ${repo.description}`);
  if (repo.language) lines.push(`  Language: ${repo.language}`);
  if (repo.topics?.length) lines.push(`  Topics: ${repo.topics.join(', ')}`);
  if (detailed) {
    lines.push(`  Created: ${repo.created_at}`);
    lines.push(`  Updated: ${repo.updated_at}`);
    if (repo.license) lines.push(`  License: ${repo.license.name}`);
  }
  return lines.join('\n');
}

export function formatLanguageBreakdown(languages: LanguageBreakdown): string {
  const total = Object.values(languages).reduce((sum, bytes) => sum + bytes, 0);
  if (total === 0) return 'No language data available.';

  const sorted = Object.entries(languages).sort((a, b) => b[1] - a[1]);
  const lines = sorted.map(([lang, bytes]) => {
    const pct = ((bytes / total) * 100).toFixed(1);
    return `  ${lang}: ${pct}% (${formatNumber(bytes)} bytes)`;
  });
  return `Language breakdown (total ${formatNumber(total)} bytes):\n${lines.join('\n')}`;
}

export function formatContributors(contributors: Contributor[]): string {
  if (!contributors.length) return 'No contributor data available.';
  const lines = contributors.map((c, index) => `${index + 1}. ${c.login} — ${formatNumber(c.contributions)} contributions (${c.html_url})`);
  return `Top contributors:\n${lines.join('\n')}`;
}

export function formatIssues(result: { total_count: number; items: Issue[] }): string {
  const items = result.items
    .map((issue) => {
      const labels = [issue.state, `${issue.comments} comments`].join(' | ');
      return `#${issue.number} ${issue.title}\n  ${labels}\n  ${issue.html_url}`;
    })
    .join('\n\n');
  return `Found ${formatNumber(result.total_count)} issues:\n\n${items}`;
}

export function formatRateLimit(rateLimit: RateLimitInfo): string {
  const resetDate = new Date(rateLimit.reset * 1000).toISOString();
  return `GitHub API rate limit:\n  Limit: ${formatNumber(rateLimit.limit)}\n  Used: ${formatNumber(rateLimit.used)}\n  Remaining: ${formatNumber(rateLimit.remaining)}\n  Resets at: ${resetDate}`;
}
