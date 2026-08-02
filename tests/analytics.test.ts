import { describe, it, expect } from 'vitest';
import { buildTrendingReport, compareRepositories, computeRepoHealth } from '../src/analytics.js';
import type { Repository } from '../src/types.js';

function createRepo(partial: Partial<Repository> = {}): Repository {
  return {
    id: 1,
    node_id: 'node1',
    name: 'demo',
    full_name: 'owner/demo',
    description: 'A demo repo',
    html_url: 'https://github.com/owner/demo',
    stargazers_count: 1000,
    watchers_count: 1000,
    language: 'TypeScript',
    created_at: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString(),
    updated_at: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString(),
    pushed_at: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
    forks_count: 100,
    open_issues_count: 10,
    topics: ['ai', 'mcp'],
    owner: { login: 'owner', id: 1, avatar_url: '', html_url: '' },
    license: { name: 'MIT License', spdx_id: 'MIT' },
    ...partial,
  };
}

describe('computeRepoHealth', () => {
  it('returns a grade between A and F', () => {
    const repo = createRepo();
    const health = computeRepoHealth(repo, { TypeScript: 1000 }, [{ login: 'alice', id: 1, avatar_url: '', html_url: '', contributions: 50 }]);
    expect(health.score).toBeGreaterThan(0);
    expect(health.score).toBeLessThanOrEqual(100);
    expect(['A', 'B', 'C', 'D', 'F']).toContain(health.grade);
    expect(health.summary).toContain(repo.full_name);
  });

  it('warns about stale repositories', () => {
    const oldDate = new Date(Date.now() - 400 * 24 * 60 * 60 * 1000).toISOString();
    const repo = createRepo({ updated_at: oldDate, pushed_at: oldDate });
    const health = computeRepoHealth(repo, {}, []);
    expect(health.warnings.some((w) => w.includes('days ago'))).toBe(true);
  });

  it('penalizes missing license', () => {
    const repo = createRepo({ license: null });
    const health = computeRepoHealth(repo, { TypeScript: 1000 }, []);
    expect(health.warnings.some((w) => w.includes('license'))).toBe(true);
    expect(health.dimensions.quality).toBeLessThan(15);
  });
});

describe('buildTrendingReport', () => {
  it('aggregates languages and topics', () => {
    const repos = [
      createRepo({ full_name: 'a/one', language: 'TypeScript', stargazers_count: 500, topics: ['ai'] }),
      createRepo({ full_name: 'a/two', language: 'Python', stargazers_count: 300, topics: ['ai', 'ml'] }),
      createRepo({ full_name: 'a/three', language: 'TypeScript', stargazers_count: 200, topics: ['ml'] }),
    ];
    const report = buildTrendingReport(repos);
    expect(report.totalRepositories).toBe(3);
    expect(report.totalStars).toBe(1000);
    expect(report.languages.map((l) => l.language)).toContain('TypeScript');
    expect(report.topics.map((t) => t.topic)).toContain('ai');
    expect(report.hottestRepo?.full_name).toBe('a/one');
  });

  it('handles empty input', () => {
    const report = buildTrendingReport([]);
    expect(report.totalRepositories).toBe(0);
    expect(report.totalStars).toBe(0);
    expect(report.averageStars).toBe(0);
  });
});

describe('compareRepositories', () => {
  it('ranks repositories by composite score', () => {
    const repos = [
      createRepo({ full_name: 'a/low', stargazers_count: 10, forks_count: 1 }),
      createRepo({ full_name: 'a/high', stargazers_count: 10000, forks_count: 1000 }),
    ];
    const comparison = compareRepositories(repos);
    expect(comparison[0].name).toBe('a/high');
    expect(comparison[1].name).toBe('a/low');
  });
});
