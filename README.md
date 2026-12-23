<!-- mcp-name: io.github.tanbopiao/xiangxu -->

[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/tanbopiao/xiangxu)

# 象胥 xiangxu —— OpenAPI 服务一键转 MCP server

> 铭文：**谕言语，协辞礼**。出自《周礼·秋官》：象胥掌传王言而谕说焉，即古代传译使节。
> 象胥把王命译给四方，本算子把任意 OpenAPI 服务译成 MCP 工具，让智能体听得懂、调得动。

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
一个纯标准库、单文件、零第三方依赖的 MCP server：给它一份 OpenAPI 3.x 规格文件（或 URL），
它就把每个 operation 变成一个 MCP 工具，智能体通过 `tools/list` 发现、`tools/call` 调用，
调用被转发为对目标服务的真实 HTTP 请求。

## 功能

- **OpenAPI → MCP 工具**：遍历 `paths`，按 HTTP 方法生成工具名前缀（get/create/update/patch/delete），便于智能体区分读写操作；
- **Schema 转换**：OpenAPI schema 就地展开一层 `$ref`，转成 MCP `inputSchema`；
- **参数处理**：路径参数逐段 `quote` 编码、查询参数 `urlencode`、header 参数透传、JSON body 走 `application/json`；
- **MCP stdio 协议**：JSON-RPC 2.0，`initialize` → `tools/list` → `tools/call`。

## 用法

```bash
# 从本地规格文件启动
python3 xiangxu.py --spec openapi.json --base-url http://127.0.0.1:8000

# 或从 URL 拉取规格（如 FastAPI 自带的 /openapi.json）
python3 xiangxu.py --spec-url http://127.0.0.1:8000/openapi.json --base-url http://127.0.0.1:8000
```

### MCP 客户端配置示例

```json
{
  "mcpServers": {
    "xiangxu": {
      "command": "python3",
      "args": [
        "/path/to/xiangxu.py",
        "--spec-url", "http://127.0.0.1:8000/openapi.json",
        "--base-url", "http://127.0.0.1:8000"
      ]
    }
  }
}
```

## 与上游的取舍

上游 [tadata-org/fastapi_mcp](https://github.com/tadata-org/fastapi_mcp)（MIT）依赖
fastapi + httpx + pydantic，面向 FastAPI 应用对象。本算子的取舍：

| 维度 | 上游 | 本算子 |
| --- | --- | --- |
| 输入 | FastAPI 应用对象 | 任何 OpenAPI 3.x 规格（文件或 URL） |
| 依赖 | fastapi、httpx、pydantic | 零依赖，纯标准库 |
| 传输 | stdio + SSE | 仅 stdio |
| 其他 | OAuth 代理、动态注册、模型重推导 | 砍掉；保留核心：规格 → 工具定义 → HTTP 转发 |

修复上游 issue [#354](https://github.com/tadata-org/fastapi_mcp/issues/354)：
路径参数一律 `quote` 编码后再拼接，避免特殊字符破坏 URL。

## 边界（如实声明）

- 只支持 OpenAPI 3.x JSON 规格；YAML 规格请先转 JSON；
- 无 `operationId` 的非 GET/POST operation 会被跳过，避免工具重名；
- 不处理鉴权：需要认证的服务请自行在 header 参数中传入凭据，或在前置网关完成；
- 未实现 SSE / OAuth 代理 / 动态注册。

## 致谢与理念

- 上游项目：[tadata-org/fastapi_mcp](https://github.com/tadata-org/fastapi_mcp)（MIT License），感谢其开源探索；
- 本算子为**独立重写、无代码血缘**：未复制上游任何代码，仅借鉴其公开文档中的功能语义与已知问题；
- 复刻哲学：轻量化——单文件、零依赖、纯标准库，把一个功能做对、做小、可审计；
- 铭文出处：《周礼·秋官》。

## License

MIT © tanbopiao


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is xiangxu?**
象胥 xiangxu —— OpenAPI 服务一键转 MCP server (xiangxu) — 一个纯标准库、单文件、零第三方依赖的 MCP server：给它一份 OpenAPI 3.x 规格文件（或 URL）， 它就把每个 operation 变成一个 MCP 工具，智能体通过 tools/list 发现、tools/call 调. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（32 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->

## Agent 一键接入

```bash
python3 xiangxu.py --spec openapi.json --base-url http://127.0.0.1:8000
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
