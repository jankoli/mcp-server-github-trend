#!/usr/bin/env node
import { McpServer } from '@modelcontextprotocol/server';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';
import { loadConfig } from './config.js';
import { GitHubClient } from './github.js';
import { createTools } from './tools.js';
import { Logger } from './logger.js';

const packageVersion = '2.0.0';

export async function main() {
  const config = loadConfig();
  const logger = new Logger(config.logLevel);

  logger.info('Starting mcp-server-github-trend', { version: packageVersion });

  const client = new GitHubClient(config);
  const tools = createTools(client);

  const server = new McpServer({
    name: 'mcp-server-github-trend',
    version: packageVersion,
  });

  for (const tool of tools) {
    server.registerTool(
      tool.name,
      {
        description: tool.description,
        inputSchema: tool.inputSchema,
      },
      tool.handler
    );
  }

  const transport = new StdioServerTransport();
  await server.connect(transport);

  logger.info('MCP server connected and ready', { toolCount: tools.length });
}

if (process.argv.length > 2) {
  import('./cli.js').catch((error) => {
    console.error('Failed to load CLI:', error);
    process.exit(1);
  });
} else {
  main().catch((error) => {
    console.error('Fatal error:', error);
    process.exit(1);
  });
}
