import { describe, it, expect } from 'vitest';
import { formatRepo, formatLanguageBreakdown, formatContributors, formatIssues } from '../src/formatters.js';
import type { Repository } from '../src/types.js';

describe('formatRepo', () => {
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
