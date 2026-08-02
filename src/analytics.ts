import type { Contributor, LanguageBreakdown, Repository } from './types.js';

export interface RepositoryHealth {
  score: number;
  grade: 'A' | 'B' | 'C' | 'D' | 'F';
  dimensions: {
    popularity: number;
    maintenance: number;
    community: number;
    quality: number;
    documentation: number;
  };
  summary: string;
  warnings: string[];
}

export interface TrendingReport {
  totalRepositories: number;
  totalStars: number;
  averageStars: number;
  languages: { language: string; count: number; stars: number }[];
  topics: { topic: string; count: number }[];
  newestRepo?: Repository;
  hottestRepo?: Repository;
}

export interface RepositoryComparison {
  name: string;
  stars: number;
  forks: number;
  openIssues: number;
  language: string | null;
  createdAt: string;
  updatedAt: string;
  score: number;
}

function daysSince(dateString: string): number {
  const then = new Date(dateString).getTime();
  const now = Date.now();
  return Math.floor((now - then) / (1000 * 60 * 60 * 24));
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

export function computeRepoHealth(
  repo: Repository,
  languages: LanguageBreakdown,
  contributors: Contributor[]
): RepositoryHealth {
  const warnings: string[] = [];

  // Popularity: logarithmic scale up to 30 points
  const popularity = clamp(Math.log10(repo.stargazers_count + 1) * 6, 0, 30);

  // Maintenance: up to 25 points
  const updatedDays = daysSince(repo.updated_at);
  const pushedDays = daysSince(repo.pushed_at);
  let maintenance = 0;
  if (updatedDays <= 30) maintenance += 20;
  else if (updatedDays <= 90) maintenance += 12;
  else if (updatedDays <= 180) maintenance += 5;
  else warnings.push(`Last update was ${updatedDays} days ago`);
  if (pushedDays <= 7) maintenance += 5;
  maintenance = clamp(maintenance, 0, 25);

  // Community: up to 20 points
  const community = clamp(
    Math.log10(repo.forks_count + 1) * 4 + Math.log10(contributors.length + 1) * 8,
    0,
    20
  );

  // Quality: up to 15 points
  let quality = 0;
  if (repo.description && repo.description.length > 10) quality += 4;
  else warnings.push('Repository lacks a meaningful description');
  if (repo.topics && repo.topics.length > 0) quality += 3;
  if (repo.license) quality += 4;
  else warnings.push('No license detected');
  if (Object.keys(languages).length > 0) quality += 4;
  quality = clamp(quality, 0, 15);

  // Documentation: up to 10 points
  let documentation = 0;
  if (repo.topics?.some((t) => t.toLowerCase().includes('docs'))) documentation += 2;
  documentation += clamp((repo.topics?.length ?? 0) * 0.5, 0, 4);
  if (repo.description && repo.description.length > 30) documentation += 4;
  documentation = clamp(documentation, 0, 10);

  const score = Math.round(popularity + maintenance + community + quality + documentation);

  let grade: RepositoryHealth['grade'];
  if (score >= 85) grade = 'A';
  else if (score >= 70) grade = 'B';
  else if (score >= 55) grade = 'C';
  else if (score >= 40) grade = 'D';
  else grade = 'F';

  const summary =
    `${repo.full_name} scores ${score}/100 (Grade ${grade}). ` +
    `Popularity ${Math.round(popularity)}/30, Maintenance ${Math.round(maintenance)}/25, ` +
    `Community ${Math.round(community)}/20, Quality ${Math.round(quality)}/15, ` +
    `Documentation ${Math.round(documentation)}/10.`;

  return { score, grade, dimensions: { popularity, maintenance, community, quality, documentation }, summary, warnings };
}

export function buildTrendingReport(repositories: Repository[]): TrendingReport {
  const totalRepositories = repositories.length;
  const totalStars = repositories.reduce((sum, r) => sum + r.stargazers_count, 0);
  const averageStars = totalRepositories ? Math.round(totalStars / totalRepositories) : 0;

  const languageMap = new Map<string, { count: number; stars: number }>();
  const topicMap = new Map<string, number>();

  for (const repo of repositories) {
    if (repo.language) {
      const existing = languageMap.get(repo.language) ?? { count: 0, stars: 0 };
      existing.count += 1;
      existing.stars += repo.stargazers_count;
      languageMap.set(repo.language, existing);
    }
    for (const topic of repo.topics ?? []) {
      topicMap.set(topic, (topicMap.get(topic) ?? 0) + 1);
    }
  }

  const languages = Array.from(languageMap.entries())
    .map(([language, data]) => ({ language, ...data }))
    .sort((a, b) => b.count - a.count || b.stars - a.stars)
    .slice(0, 10);

  const topics = Array.from(topicMap.entries())
    .map(([topic, count]) => ({ topic, count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 10);

  const sortedByStars = [...repositories].sort((a, b) => b.stargazers_count - a.stargazers_count);
  const sortedByCreated = [...repositories].sort(
    (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
  );

  return {
    totalRepositories,
    totalStars,
    averageStars,
    languages,
    topics,
    newestRepo: sortedByCreated[0],
    hottestRepo: sortedByStars[0],
  };
}

export function compareRepositories(repositories: Repository[]): RepositoryComparison[] {
  return repositories
    .map((repo) => ({
      name: repo.full_name,
      stars: repo.stargazers_count,
      forks: repo.forks_count,
      openIssues: repo.open_issues_count,
      language: repo.language,
      createdAt: repo.created_at,
      updatedAt: repo.updated_at,
      score: Math.round(
        Math.log10(repo.stargazers_count + 1) * 10 +
          Math.log10(repo.forks_count + 1) * 5 +
          Math.max(0, 10 - daysSince(repo.updated_at) / 30)
      ),
    }))
    .sort((a, b) => b.score - a.score);
}
