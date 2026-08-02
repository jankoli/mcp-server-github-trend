import { describe, it, expect } from 'vitest';
import { formatRepo, formatLanguageBreakdown, formatContributors, formatIssues, formatUser, formatReleases, formatHealth, formatTrendingReport, formatComparison } from '../src/formatters.js';
import { computeRepoHealth, buildTrendingReport, compareRepositories } from '../src/analytics.js';
import type { Repository } from '../src/types.js';

const repo: Repository = {
  id: 1,
  node_id: 'node1',
  name: 'demo',
  full_name: 'owner/demo',
  description: 'A demo repo',
  html_url: 'https://github.com/owner/demo',
  stargazers_count: 1000,
  watchers_count: 1000,
  language: 'TypeScript',
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-06-01T00:00:00Z',
  pushed_at: '2024-06-01T00:00:00Z',
  forks_count: 100,
  open_issues_count: 10,
  topics: ['ai', 'mcp'],
  owner: { login: 'owner', id: 1, avatar_url: '', html_url: '' },
  license: { name: 'MIT License', spdx_id: 'MIT' },
};

describe('formatRepo', () => {
  it('formats basic repository info', () => {
    const text = formatRepo(repo);
    expect(text).toContain('owner/demo');
    expect(text).toContain('1,000');
    expect(text).toContain('TypeScript');
    expect(text).toContain('ai, mcp');
  });

  it('includes detailed fields when requested', () => {
    const text = formatRepo(repo, true);
    expect(text).toContain('Created:');
    expect(text).toContain('License: MIT License');
  });
});

describe('formatLanguageBreakdown', () => {
  it('formats percentages correctly', () => {
    const text = formatLanguageBreakdown({ TypeScript: 700, JavaScript: 300 });
    expect(text).toContain('TypeScript: 70.0%');
    expect(text).toContain('JavaScript: 30.0%');
  });

  it('handles empty input', () => {
    expect(formatLanguageBreakdown({})).toBe('No language data available.');
  });
});

describe('formatContributors', () => {
  it('formats contributors list', () => {
    const text = formatContributors([
      { login: 'alice', id: 1, avatar_url: '', html_url: 'https://github.com/alice', contributions: 42 },
    ]);
    expect(text).toContain('alice');
    expect(text).toContain('42 contributions');
  });

  it('handles empty contributors', () => {
    expect(formatContributors([])).toBe('No contributor data available.');
  });
});

describe('formatIssues', () => {
  it('formats issue results', () => {
    const text = formatIssues({
      total_count: 1,
      items: [
        {
          id: 1,
          number: 42,
          title: 'Bug report',
          state: 'open',
          html_url: 'https://github.com/owner/demo/issues/42',
          user: { login: 'alice' },
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-02T00:00:00Z',
          comments: 3,
          body: null,
        },
      ],
    });
    expect(text).toContain('#42 Bug report');
    expect(text).toContain('open');
    expect(text).toContain('3 comments');
  });
});

describe('formatUser', () => {
  it('includes profile fields', () => {
    const text = formatUser({
      login: 'alice',
      id: 1,
      avatar_url: '',
      html_url: 'https://github.com/alice',
      type: 'User',
      name: 'Alice',
      company: '@example',
      location: 'Earth',
      blog: 'https://example.com',
      bio: 'Developer',
      public_repos: 42,
      followers: 100,
      following: 50,
      created_at: '2020-01-01T00:00:00Z',
    });
    expect(text).toContain('Alice');
    expect(text).toContain('@alice');
    expect(text).toContain('42');
  });
});

describe('formatReleases', () => {
  it('lists releases', () => {
    const text = formatReleases([
      {
        id: 1,
        tag_name: 'v1.0.0',
        name: 'First release',
        body: 'Notes',
        html_url: 'https://github.com/owner/demo/releases/v1.0.0',
        published_at: '2024-01-01T00:00:00Z',
        draft: false,
        prerelease: false,
        author: { login: 'alice' },
      },
    ]);
    expect(text).toContain('v1.0.0');
    expect(text).toContain('First release');
  });

  it('handles empty releases', () => {
    expect(formatReleases([])).toBe('No releases found.');
  });
});

describe('formatHealth', () => {
  it('shows score and dimensions', () => {
    const health = computeRepoHealth(repo, { TypeScript: 1000 }, []);
    const text = formatHealth(health);
    expect(text).toContain('Health Score:');
    expect(text).toContain('/100');
  });
});

describe('formatTrendingReport', () => {
  it('renders report summary', () => {
    const report = buildTrendingReport([repo]);
    const text = formatTrendingReport(report);
    expect(text).toContain('Trending Report');
    expect(text).toContain('owner/demo');
  });
});

describe('formatComparison', () => {
  it('ranks repositories', () => {
    const comparison = compareRepositories([repo]);
    const text = formatComparison(comparison);
    expect(text).toContain('Repository Comparison');
    expect(text).toContain('owner/demo');
  });
});
