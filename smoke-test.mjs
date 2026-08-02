import { Client } from '@modelcontextprotocol/client';
import { StdioClientTransport } from '@modelcontextprotocol/client/stdio';

const transport = new StdioClientTransport({
  command: 'node',
  args: ['dist/index.js'],
});

const client = new Client({ name: 'test-client', version: '1.0.0' });

async function main() {
  await client.connect(transport);

  const tools = await client.listTools();
  console.log(`✅ Listed ${tools.tools.length} tools`);

  const repo = await client.callTool({
    name: 'get_repository',
    arguments: { owner: 'modelcontextprotocol', repo: 'servers' },
  });
  console.log('✅ Tool call result:', JSON.stringify(repo.content, null, 2).slice(0, 500));

  await transport.close();
  process.exit(0);
}

main().catch((error) => {
  console.error('Test failed:', error);
  process.exit(1);
});

setTimeout(() => {
  console.error('Test timed out');
  process.exit(1);
}, 15000);
