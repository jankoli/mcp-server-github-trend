import type { Contributor, Issue, LanguageBreakdown, RateLimitInfo, Release, Repository, User } from './types.js';
import type { RepositoryComparison, RepositoryHealth, TrendingReport } from './analytics.js';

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

export function formatUser(user: User): string {
  const lines = [
    `${user.name ?? user.login} (@${user.login}) — ${user.type}`,
    `  URL: ${user.html_url}`,
    `  Public repos: ${formatNumber(user.public_repos)} | Followers: ${formatNumber(user.followers)} | Following: ${formatNumber(user.following)}`,
  ];
  if (user.company) lines.push(`  Company: ${user.company}`);
  if (user.location) lines.push(`  Location: ${user.location}`);
  if (user.blog) lines.push(`  Blog: ${user.blog}`);
  if (user.bio) lines.push(`  Bio: ${user.bio}`);
  lines.push(`  Joined: ${user.created_at}`);
  return lines.join('\n');
}

export function formatUsers(result: { total_count: number; items: User[] }): string {
  const items = result.items.map((user) => formatUser(user)).join('\n\n');
  return `Found ${formatNumber(result.total_count)} users:\n\n${items}`;
}

export function formatReleases(releases: Release[]): string {
  if (!releases.length) return 'No releases found.';
  const items = releases.map((release) => {
    const flags = [release.draft ? 'draft' : null, release.prerelease ? 'prerelease' : null].filter(Boolean).join(' | ');
    return `${release.tag_name}${release.name ? ` — ${release.name}` : ''}\n  ${flags ? `(${flags}) ` : ''}Published: ${release.published_at}\n  ${release.html_url}`;
  });
  return `Releases:\n${items.join('\n\n')}`;
}

export function formatHealth(health: RepositoryHealth): string {
  const dims = health.dimensions;
  const lines = [
    `Health Score: ${health.score}/100 (Grade ${health.grade})`,
    `  Popularity:     ${Math.round(dims.popularity)}/30`,
    `  Maintenance:    ${Math.round(dims.maintenance)}/25`,
    `  Community:      ${Math.round(dims.community)}/20`,
    `  Quality:        ${Math.round(dims.quality)}/15`,
    `  Documentation:  ${Math.round(dims.documentation)}/10`,
    '',
    health.summary,
  ];
  if (health.warnings.length) {
    lines.push('', 'Suggestions:', ...health.warnings.map((w) => `  • ${w}`));
  }
  return lines.join('\n');
}

export function formatTrendingReport(report: TrendingReport): string {
  const lines = [
    'Trending Report',
    `  Repositories: ${formatNumber(report.totalRepositories)}`,
    `  Total stars:  ${formatNumber(report.totalStars)}`,
    `  Average stars: ${formatNumber(report.averageStars)}`,
    '',
    'Top languages:',
    ...report.languages.map(
      (l) => `  ${l.language}: ${formatNumber(l.count)} repos, ${formatNumber(l.stars)} stars`
    ),
    '',
    'Top topics:',
    ...report.topics.map((t) => `  #${t.topic}: ${formatNumber(t.count)} repos`),
  ];
  if (report.hottestRepo) {
    lines.push('', `Hottest repo: ${report.hottestRepo.full_name} (${formatNumber(report.hottestRepo.stargazers_count)} stars)`);
  }
  if (report.newestRepo) {
    lines.push(`Newest repo: ${report.newestRepo.full_name} (created ${report.newestRepo.created_at})`);
  }
  return lines.join('\n');
}

export function formatComparison(comparisons: RepositoryComparison[]): string {
  const header = 'Repository Comparison (ranked by composite score)';
  const rows = comparisons.map((c, i) => {
    return `${i + 1}. ${c.name}\n     Score: ${c.score} | Stars: ${formatNumber(c.stars)} | Forks: ${formatNumber(
      c.forks
    )} | Issues: ${formatNumber(c.openIssues)} | Language: ${c.language ?? 'N/A'}\n     Updated: ${c.updatedAt}`;
  });
  return [header, '', ...rows].join('\n');
}
