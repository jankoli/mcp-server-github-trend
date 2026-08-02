# 贡献指南

感谢你对 `mcp-server-github-trend` 的关注。在提交贡献之前，请先阅读以下约定。

## 开发环境

```bash
npm install
npm run build
npm test
```

## 代码结构

- `src/config.ts` — 配置加载与环境变量解析
- `src/cache.ts` — 内存 TTL 缓存
- `src/logger.ts` — 结构化日志
- `src/github.ts` — GitHub API 客户端，包含重试与超时逻辑
- `src/formatters.ts` — 输出格式化
- `src/analytics.ts` — 仓库健康度、对比、趋势聚合等分析逻辑
- `src/tools.ts` — MCP 工具注册
- `src/index.ts` — 服务入口，同时根据参数分发到 CLI
- `src/cli.ts` — 命令行界面
- `tests/` — 单元测试

## 新增工具的流程

1. 在 `src/github.ts` 的 `GitHubClient` 中添加对应的数据获取方法
2. 在 `src/formatters.ts` 中添加输出格式化函数
3. 如果涉及分析/聚合，在 `src/analytics.ts` 中补充逻辑
4. 在 `src/tools.ts` 的 `createTools` 中注册工具，使用 Zod 定义输入 Schema
5. 如适合 CLI 使用，在 `src/cli.ts` 中添加子命令
6. 在 `tests/` 中补充单元测试
7. 更新 `README.md` 的能力表格和 CLI 参考

## 提交规范

- 使用英文或中文提交信息均可，但请保证信息清晰
- 一次 PR 尽量只聚焦一个改动点
- 确保 `npm run lint`、`npm test`、`npm run smoke` 都能通过

## 行为准则

保持友善、尊重不同的技术观点，让项目成为一个对新手友好的协作空间。
