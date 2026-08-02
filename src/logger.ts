import type { ServerConfig } from './types.js';

type LogLevel = ServerConfig['logLevel'];

const LEVELS: Record<LogLevel, number> = {
  silent: 0,
  error: 1,
  warn: 2,
  info: 3,
  debug: 4,
};

export class Logger {
  private level: number;

  constructor(level: LogLevel = 'info') {
    this.level = LEVELS[level] ?? LEVELS.info;
  }

  private log(levelLabel: string, message: string, meta?: unknown): void {
    const timestamp = new Date().toISOString();
    const metaStr = meta !== undefined ? ` ${JSON.stringify(meta)}` : '';
    process.stderr.write(`[${timestamp}] [${levelLabel}] ${message}${metaStr}\n`);
  }

  error(message: string, meta?: unknown): void {
    if (this.level >= LEVELS.error) this.log('ERROR', message, meta);
  }

  warn(message: string, meta?: unknown): void {
    if (this.level >= LEVELS.warn) this.log('WARN', message, meta);
  }

  info(message: string, meta?: unknown): void {
    if (this.level >= LEVELS.info) this.log('INFO', message, meta);
  }

  debug(message: string, meta?: unknown): void {
    if (this.level >= LEVELS.debug) this.log('DEBUG', message, meta);
  }
}

export const globalLogger = new Logger();
