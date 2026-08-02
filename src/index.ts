#!/usr/bin/env node
import { McpServer } from '@modelcontextprotocol/server';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';
import {
  searchRepositoriesTool,
  getRepositoryTool,
  getReadmeTool,
  getUserRepositoriesTool,
  getTrendingRepositoriesTool,
} from './tools.js';

const server = new McpServer({
  name: 'mcp-server-github-trend',
  version: '1.0.0',
});

server.registerTool(
  searchRepositoriesTool.name,
  {
    description: searchRepositoriesTool.description,
    inputSchema: searchRepositoriesTool.inputSchema,
  },
  searchRepositoriesTool.handler
);

server.registerTool(
  getRepositoryTool.name,
  {
    description: getRepositoryTool.description,
    inputSchema: getRepositoryTool.inputSchema,
  },
  getRepositoryTool.handler
);

server.registerTool(
  getReadmeTool.name,
  {
    description: getReadmeTool.description,
    inputSchema: getReadmeTool.inputSchema,
  },
  getReadmeTool.handler
);

server.registerTool(
  getUserRepositoriesTool.name,
  {
    description: getUserRepositoriesTool.description,
    inputSchema: getUserRepositoriesTool.inputSchema,
  },
  getUserRepositoriesTool.handler
);

server.registerTool(
  getTrendingRepositoriesTool.name,
  {
    description: getTrendingRepositoriesTool.description,
    inputSchema: getTrendingRepositoriesTool.inputSchema,
  },
  getTrendingRepositoriesTool.handler
);

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((error) => {
  console.error('Fatal error:', error);
  process.exit(1);
});
