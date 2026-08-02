# mcp-server-github-trend

<p align="center">
  <strong>为 AI 助手打造的 GitHub 开源情报中枢</strong><br/>
  在 Claude、Cursor、VS Code、TRAE 等支持 MCP 的客户端中，直接查询趋势仓库、分析项目语言构成、追踪贡献者生态。
</p>

<p align="center">
  <a href="https://github.com/jankoli/mcp-server-github-trend/actions/workflows/ci.yml"><img src="https://github.com/jankoli/mcp-server-github-trend/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://www.npmjs.com/package/mcp-server-github-trend"><img src="https://img.shields.io/npm/v/mcp-server-github-trend.svg" alt="npm version" /></a>
  <img src="https://img.shields.io/badge/node-%3E%3D18.0.0-blue" alt="Node.js >= 18" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License: MIT" /></a>
</p>

---

## 目录

- [为什么需要它](#为什么需要它)
- [核心能力](#核心能力)
- [架构设计](#架构设计)
- [快速开始](#快速开始)
- [客户端配置](#客户端配置)
- [使用示例](#使用示例)
- [环境变量](#环境变量)
- [开发与测试](#开发与测试)
- [参与贡献](#参与贡献)
- [许可证](#许可证)

---

## 为什么需要它

GitHub 官方于 2022 年下线了 Trending 页面，但开发者对高质量开源情报的需求并未减少。无论是选型技术栈、追踪竞品动态，还是寻找可贡献的项目，都需要在仓库、语言、贡献者、Issue 之间做交叉分析。

这个 MCP Server 把 GitHub REST API 封装成 9 个语义清晰的工具，让 AI 助手能够：

- 在对话中直接搜索和读取仓库信息，无需切换浏览器标签
- 通过时间窗口发现近期崛起的新项目
- 分析仓库语言构成与核心贡献者，辅助技术决策
- 查询 Issue 分布，识别社区活跃度和待解决问题

所有调用都经过统一的缓存、重试与限流处理，在免费额度内也能保持稳定响应。

---

## 核心能力

| 工具 | 能力 | 典型场景 |
|------|------|----------|
| `search_repositories` | 关键词搜索仓库，支持语言、排序、分页 | "找一下 Rust 写的 MCP Server" |
| `get_repository` | 获取仓库完整元数据 | "modelcontextprotocol/servers 有多少 star" |
| `get_readme` | 读取 README 原文 | "看一下这个项目的使用说明" |
| `get_user_repositories` | 列出用户/组织的最新仓库 | "google 最近开源了什么" |
| `get_trending_repositories` | 发现近期高星新仓库 | "本周 TypeScript 领域的热门新项目" |
| `get_repository_languages` | 分析仓库语言占比 | "这个项目主要用什么语言写的" |
| `get_repository_contributors` | 查看核心贡献者 | "谁在主导这个项目" |
| `search_issues` | 搜索 Issue 和 PR | "找 React 生态里的 good first issue" |
| `get_rate_limit` | 查询当前 API 配额 | "还剩多少请求额度" |

---

## 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                      MCP Client                             │
│         Claude / Cursor / VS Code / TRAE                    │
└───────────────────────┬─────────────────────────────────────┘
                        │ stdio
┌───────────────────────▼─────────────────────────────────────┐
│                 mcp-server-github-trend                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │   Config     │  │   Logger     │  │   Tool Registry  │  │
│  │  loadConfig  │  │ structured   │  │  9 MCP tools     │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  In-Memory   │  │ GitHubClient │  │   Retry + Abort  │  │
│  │  TTL Cache   │  │ REST client  │  │  exponential     │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTPS
┌───────────────────────▼─────────────────────────────────────┐
│                     GitHub REST API                         │
└─────────────────────────────────────────────────────────────┘
```

设计要点：

- **工具即接口**：每个工具都是独立的 Zod Schema + Handler，类型安全且便于扩展
- **智能缓存**：热点数据（仓库信息、语言占比）默认缓存 60 秒，降低 API 调用次数
- **弹性重试**：对 429 / 5xx 错误自动进行指数退避重试，最大 3 次
- **可配置**：通过环境变量控制超时、重试、缓存、日志级别，无需改代码
- **请求熔断**：内置 AbortController 超时控制，避免单次调用拖垮整个会话

---

## 快速开始

### 方式一：npx 直接运行（推荐）

无需安装，配置客户端时直接使用：

```bash
npx -y mcp-server-github-trend
```

### 方式二：全局安装

```bash
npm install -g mcp-server-github-trend
mcp-server-github-trend
```

### 方式三：本地开发

```bash
git clone https://github.com/jankoli/mcp-server-github-trend.git
cd mcp-server-github-trend
npm install
npm run build
npm start
```

---

## 客户端配置

### Claude Desktop

编辑 `~/Library/Application Support/Claude/claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "github-trend": {
      "command": "npx",
      "args": ["-y", "mcp-server-github-trend"],
      "env": {
        "GITHUB_TOKEN": "ghp_xxxxxxxxxxxx"
      }
    }
  }
}
```

### VS Code

在项目 `.vscode/mcp.json` 中添加：

```json
{
  "mcp": {
    "servers": {
      "github-trend": {
        "command": "npx",
        "args": ["-y", "mcp-server-github-trend"],
        "env": {
          "GITHUB_TOKEN": "ghp_xxxxxxxxxxxx"
        }
      }
    }
  }
}
```

### Cursor

在 Cursor 设置 > MCP 中添加：

```json
{
  "mcpServers": {
    "github-trend": {
      "command": "npx",
      "args": ["-y", "mcp-server-github-trend"],
      "env": {
        "GITHUB_TOKEN": "ghp_xxxxxxxxxxxx"
      }
    }
  }
}
```

### TRAE

在 TRAE 的 MCP 配置面板中新增 server，命令填写：

```bash
npx -y mcp-server-github-trend
```

并在环境变量中填入 `GITHUB_TOKEN`。

---

## 使用示例

配置完成后，你可以在 AI 助手中直接提问：

- "最近一周 TypeScript 领域有哪些热门新仓库？"
- "帮我搜索 MCP 相关的开源项目，按 star 数排序。"
- "看看 modelcontextprotocol/servers 这个仓库的 README。"
- "列出 google 组织最近更新的仓库。"
- "分析一下 facebook/react 的语言构成和主要贡献者。"
- "在 Python 项目里找一些有 'good first issue' 标签的开放 Issue。"
- "查询一下当前 GitHub API 还剩多少请求额度。"

---

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `GITHUB_TOKEN` | — | Personal Access Token，建议配置以提升限额 |
| `GITHUB_API_BASE_URL` | `https://api.github.com` | GitHub API 基础地址，支持 GHES 等私有部署 |
| `GITHUB_REQUEST_TIMEOUT_MS` | `30000` | 单次请求超时时间 |
| `GITHUB_MAX_RETRIES` | `3` | 失败重试次数 |
| `GITHUB_RETRY_DELAY_MS` | `1000` | 重试初始间隔，按指数退避增长 |
| `GITHUB_CACHE_ENABLED` | `true` | 是否启用内存缓存 |
| `GITHUB_CACHE_TTL_MS` | `60000` | 缓存有效时间 |
| `LOG_LEVEL` | `info` | 日志级别：`silent/error/warn/info/debug` |

Token 只需要读取公开仓库的权限。如果使用 `public_repo` scope，也能满足需求；不配置 scope 的 classic token 同样可用。

---

## 开发与测试

```bash
# 安装依赖
npm install

# 类型检查
npm run lint

# 编译
npm run build

# 运行单元测试
npm test

# 运行冒烟测试（需要编译后的 dist）
npm run smoke
```

测试覆盖配置加载、缓存 TTL、格式化输出等核心模块。CI 会在 Node.js 18、20、22 三个版本上自动运行完整流程。

---

## 参与贡献

欢迎提交 Issue 和 PR。在新增工具前，建议先阅读 `src/tools.ts` 中的现有实现，并遵循以下约定：

1. 所有工具输入必须使用 Zod 定义 Schema 和类型
2. GitHub API 调用统一通过 `GitHubClient`，避免直接 fetch
3. 新增格式化逻辑放入 `src/formatters.ts`
4. 补充对应的单元测试

---

## 许可证

MIT License. 详见 [LICENSE](./LICENSE)。
