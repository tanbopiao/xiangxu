---
name: xiangxu
description: 一个纯标准库、单文件、零第三方依赖的 MCP server：给它一份 OpenAPI 3.x 规格文件（或 URL），
---

# 象胥 xiangxu —— OpenAPI 服务一键转 MCP server

一个纯标准库、单文件、零第三方依赖的 MCP server：给它一份 OpenAPI 3.x 规格文件（或 URL），

## 何时使用

- 定位：一个纯标准库、单文件、零第三方依赖的 MCP server：给它一份 OpenAPI 3.x 规格文件（或 URL），
- 详细能力边界与用法以本仓 README 为权威说明。

## 最小用法

```bash
python3 xiangxu.py --spec openapi.json --base-url http://127.0.0.1:8000
```

## 自检

```bash
# 本仓未提供独立自检命令；以 README 验证节为准
```
