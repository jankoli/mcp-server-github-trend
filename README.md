# mcp-server-github-trend

一个用于发现 GitHub 开源趋势、搜索仓库、读取 README 的 [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) 服务器。

GitHub 官方已于 2022 年下线 Trending 标签页，这个 MCP Server 通过 GitHub Search API 帮你继续追踪热门开源项目。

> An MCP server for discovering GitHub open-source trends, searching repositories, and reading READMEs.

## 功能

| Tool | 说明 |
|------|------|
| `search_repositories` | 按关键词搜索仓库，支持语言、排序、分页 |
| `get_repository` | 获取单个仓库的详细信息 |
| `get_readme` | 读取仓库 README 原文 |
| `get_user_repositories` | 列出指定用户/组织的最新仓库 |
| `get_trending_repositories` | 发现近期创建的高星仓库（替代已下线的 GitHub Trending） |

## 安装

### 1. 本地使用

```bash
npm install -g mcp-server-github-trend
```

或在项目内：

```bash
npm install mcp-server-github-trend
```

### 2. npx 直接运行（无需安装）

```bash
npx mcp-server-github-trend
```

## 配置

### GitHub Token（可选但建议）

未配置 Token 时也可访问公开接口，但请求频率受限。建议设置 `GITHUB_TOKEN`：

```bash
export GITHUB_TOKEN=your_github_personal_access_token
```

Token 只需 `public_repo` 或无需 scope 即可读取公开仓库。

### Claude Desktop 配置

编辑 `~/Library/Application Support/Claude/claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "github-trend": {
      "command": "npx",
      "args": ["-y", "mcp-server-github-trend"],
      "env": {
        "GITHUB_TOKEN": "your_github_personal_access_token"
      }
    }
  }
}
```

### VS Code 配置

在项目 `.vscode/mcp.json` 中添加：

```json
{
  "mcp": {
    "servers": {
      "github-trend": {
        "command": "npx",
        "args": ["-y", "mcp-server-github-trend"],
        "env": {
          "GITHUB_TOKEN": "your_github_personal_access_token"
        }
      }
    }
  }
}
```

### Cursor 配置

在 Cursor 的 MCP 设置中添加：

```json
{
  "mcpServers": {
    "github-trend": {
      "command": "npx",
      "args": ["-y", "mcp-server-github-trend"],
      "env": {
        "GITHUB_TOKEN": "your_github_personal_access_token"
      }
    }
  }
}
```

## 使用示例

配置完成后，你可以在 AI 助手中直接提问：

- "最近一周 TypeScript 领域有哪些热门新仓库？"
- "帮我搜索一下 MCP 相关的开源项目，按 star 数排序。"
- "看看 modelcontextprotocol/servers 这个仓库的 README。"
- "列出 google 组织最近更新的仓库。"

## 开发

```bash
# 安装依赖
npm install

# 编译
npm run build

# 运行
npm start
```

## 技术栈

- [MCP TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk) v2
- [Zod](https://github.com/colinhacks/zod) v4
- Native `fetch` (Node.js 18+)

## License

MIT
