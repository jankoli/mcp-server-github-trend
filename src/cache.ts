interface CacheEntry<T> {
  value: T;
  expiresAt: number;
}

export class InMemoryCache {
  private store = new Map<string, CacheEntry<unknown>>();

  constructor(
    private enabled: boolean,
    private ttlMs: number
  ) {}

  private key(parts: string[]): string {
    return parts.join('::');
  }

  get<T>(parts: string[]): T | undefined {
    if (!this.enabled) return undefined;
    const entry = this.store.get(this.key(parts)) as CacheEntry<T> | undefined;
    if (!entry) return undefined;
    if (Date.now() > entry.expiresAt) {
      this.store.delete(this.key(parts));
      return undefined;
    }
    return entry.value;
  }

  set<T>(parts: string[], value: T): void {
    if (!this.enabled) return;
    this.store.set(this.key(parts), {
      value,
      expiresAt: Date.now() + this.ttlMs,
    });
  }

  invalidate(parts: string[]): void {
    const prefix = this.key(parts);
    for (const key of this.store.keys()) {
      if (key.startsWith(prefix)) {
        this.store.delete(key);
      }
    }
  }

  clear(): void {
    this.store.clear();
  }

  size(): number {
    return this.store.size;
  }
}
