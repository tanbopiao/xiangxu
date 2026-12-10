#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""象胥 xiangxu —— OpenAPI/FastAPI 服务一键转 MCP server（轻量复刻自 tadata-org/fastapi_mcp）。

铭文：谕言语，协辞礼（《周礼·秋官》：象胥掌传王言而谕说焉，即古代传译使节）。
独立重写、无代码血缘；纯标准库单文件，零第三方依赖。

与上游取舍：
- 上游依赖 fastapi+httpx+pydantic，面向 FastAPI 应用对象；本算子只吃 OpenAPI 规格文件，
  任何符合 OpenAPI 3.x 的服务（含 FastAPI 导出的 openapi.json）都能转成 MCP 工具；
- 修复上游 issue #354：路径参数一律 quote 编码后再拼接；
- 砍掉：SSE 传输、OAuth 代理、fake 动态注册、pydantic 模型重推导；保留核心：
  OpenAPI → tools 定义 → HTTP 转发调用。

用法：
  python3 xiangxu.py --spec openapi.json --base-url http://127.0.0.1:8000
  # 或从 URL 拉取规格：
  python3 xiangxu.py --spec-url http://127.0.0.1:8000/openapi.json
MCP stdio 协议（JSON-RPC 2.0）：initialize → tools/list → tools/call。
"""

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

MCP_VERSION = "1.0"
SERVER_NAME = "xiangxu"
TIMEOUT = 30

# HTTP 方法 → 工具名前缀（读操作与写操作分开，便于智能体区分）
METHOD_PREFIX = {
    "get": "get", "post": "create", "put": "update",
    "patch": "patch", "delete": "delete", "head": "head",
}


def load_spec(args):
    """加载 OpenAPI 规格：本地文件或 URL，返回 dict。"""
    if args.spec_url:
        with urllib.request.urlopen(args.spec_url, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    path = os.path.expanduser(args.spec)
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def safe_tool_name(op_id):
    """operationId → 合法工具名；缺失时返回 None 由调用方跳过。"""
    if not op_id or not isinstance(op_id, str):
        return None
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in op_id)


def json_schema_to_input(schema, spec):
    """把 OpenAPI schema 转成 MCP inputSchema（$ref 就地展开一层）。"""
    if not isinstance(schema, dict):
        return {"type": "object", "properties": {}}
    if "$ref" in schema:
        node = spec
        for part in schema["$ref"].lstrip("#/").split("/"):
            node = node.get(part, {}) if isinstance(node, dict) else {}
        return json_schema_to_input(node, spec)
    out = {k: v for k, v in schema.items() if k != "$ref"}
    for key in ("properties", "items"):
        if isinstance(out.get(key), dict):
            out[key] = {
                pk: (json_schema_to_input(pv, spec) if isinstance(pv, dict) else pv)
                for pk, pv in out[key].items()
            } if key == "properties" else json_schema_to_input(out[key], spec)
    return out


def build_tools(spec):
    """遍历 paths，把每个 operation 变成一个 MCP 工具定义。"""
    tools = []
    for path, item in sorted((spec.get("paths") or {}).items()):
        for method, op in item.items():
            if method not in METHOD_PREFIX or not isinstance(op, dict):
                continue
            if op.get("operationId") is None and method not in ("get", "post"):
                continue  # 无 id 且非常规读写，跳过避免重名
            op_id = op.get("operationId") or f"{method}_{path.strip('/').replace('/', '_')}"
            name = safe_tool_name(op_id)
            if not name:
                continue
            params, required = [], []
            for p in op.get("parameters", []) or []:
                pdesc = p.get("description") or ""
                params.append({
                    "name": p.get("name"),
                    "in": p.get("in", "query"),
                    "description": pdesc,
                    "schema": p.get("schema", {}),
                    "required": bool(p.get("required")),
                })
                if p.get("required"):
                    required.append(p.get("name"))
            body = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema") \
                if isinstance(op.get("requestBody"), dict) else None
            if body:
                params.append({"name": "body", "in": "body",
                               "description": "JSON request body", "schema": body, "required": False})
            props = {}
            for p in params:
                sch = json_schema_to_input(p["schema"], spec)
                sch.setdefault("type", "string")
                if p["description"]:
                    sch["description"] = p["description"]
                props[p["name"]] = sch
            tools.append({
                "name": name,
                "description": (op.get("summary") or op.get("description") or f"{method.upper()} {path}").strip(),
                "inputSchema": {
                    "type": "object",
                    "properties": props,
                    "required": required,
                },
                "_meta": {"path": path, "method": method, "params": params},
            })
    return tools


def build_url(base_url, path, meta_params, args):
    """按 #354 的教训：路径参数逐段 quote，查询参数走 urlencode。"""
    used = set()
    def _sub(match):
        name = match.group(1)
        used.add(name)
        val = args.get(name, "")
        return urllib.parse.quote(str(val), safe="")
    filled = re_sub_braces(path, _sub)
    queries = [(p["name"], str(args.get(p["name"], "")))
               for p in meta_params if p["in"] == "query" and p["name"] not in used]
    url = base_url.rstrip("/") + filled
    if queries:
        url += "?" + urllib.parse.urlencode(queries)
    return url


def re_sub_braces(path, repl):
    """标准库 re.sub 的花括号替换（避免顶部 import re 之外再引依赖）。"""
    import re
    return re.sub(r"\{([^}]+)\}", repl, path)


def call_endpoint(base_url, tool, args):
    """转发 HTTP 调用；body 参数走 JSON。"""
    meta = tool["_meta"]
    url = build_url(base_url, meta["path"], meta["params"], args)
    method = meta["method"].upper()
    data = None
    headers = {"Accept": "application/json", "User-Agent": "xiangxu/1.0"}
    for p in meta["params"]:
        if p["in"] == "header" and p["name"] in args:
            headers[p["name"]] = str(args[p["name"]])
    if "body" in args and args["body"] is not None and method not in ("GET", "HEAD"):
        data = json.dumps(args["body"], ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        status = exc.code
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        parsed = raw
    return {"status": status, "body": parsed}


# ---------- MCP stdio 骨架（照道统算子谱模式） ----------

def mcp_serve(tools, base_url):
    tool_map = {t["name"]: t for t in tools}
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method", "")
        rid = req.get("id")
        result = None
        if method == "initialize":
            result = {
                "protocolVersion": req.get("params", {}).get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": MCP_VERSION},
            }
        elif method == "tools/list":
            result = {"tools": [{k: v for k, v in t.items() if not k.startswith("_")} for t in tools]}
        elif method == "tools/call":
            name = req.get("params", {}).get("name")
            args = req.get("params", {}).get("arguments", {}) or {}
            tool = tool_map.get(name)
            if not tool:
                result = {"content": [{"type": "text", "text": f"unknown tool: {name}"}], "isError": True}
            else:
                try:
                    out = call_endpoint(base_url, tool, args)
                    result = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
                except Exception as exc:  # 网络层失败如实上报
                    result = {"content": [{"type": "text", "text": f"error: {exc}"}], "isError": True}
        elif method in ("ping",):
            result = {}
        elif method == "notifications/initialized":
            continue
        if rid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser(description="象胥 xiangxu：OpenAPI → MCP server")
    ap.add_argument("--spec", help="OpenAPI 规格文件路径（JSON）")
    ap.add_argument("--spec-url", help="OpenAPI 规格 URL（优先于 --spec）")
    ap.add_argument("--base-url", required=True, help="目标服务基地址")
    args = ap.parse_args()
    spec = load_spec(args)
    tools = build_tools(spec)
    if not tools:
        sys.stderr.write("xiangxu: spec 中未发现可转换的 operation\n")
        sys.exit(2)
    sys.stderr.write(f"xiangxu: {len(tools)} tools from {spec.get('info', {}).get('title', 'spec')}\n")
    mcp_serve(tools, args.base_url)


if __name__ == "__main__":
    main()
