"""NEXUS MCP capability gateway.

Connects only to explicitly configured MCP servers. Tool descriptions and outputs are
untrusted data. Autonomous invocation is restricted to the configured read-only allowlist.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


class CapabilityUnavailable(RuntimeError):
    """Raised when a mission has no configured MCP capability for its work."""


@dataclass(frozen=True)
class MCPServerConfig:
    name: str
    url: str
    headers: dict[str, str]
    allowed_tools: frozenset[str]
    read_only_tools: frozenset[str]


def load_server_configs(raw: str | None = None) -> list[MCPServerConfig]:
    """Load the administrator-configured MCP server allowlist from environment JSON."""
    raw = os.getenv("NEXUS_MCP_SERVERS", "[]") if raw is None else raw
    try:
        entries = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("NEXUS_MCP_SERVERS must be valid JSON") from exc
    if not isinstance(entries, list):
        raise ValueError("NEXUS_MCP_SERVERS must be a JSON array")
    if len(entries) > 20:
        raise ValueError("NEXUS_MCP_SERVERS supports at most 20 configured servers")
    configs = []
    names = set()
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError("Each MCP server entry must be an object")
        name = str(item.get("name", "")).strip()
        url = str(item.get("url", "")).strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", name):
            raise ValueError(f"Invalid MCP server name: {name!r}")
        if name in names:
            raise ValueError(f"Duplicate MCP server name: {name}")
        parsed_url = urlparse(url)
        if parsed_url.scheme != "https" or not parsed_url.hostname or parsed_url.username or parsed_url.password:
            raise ValueError(f"MCP server {name} must use an HTTPS URL without embedded credentials")
        allowed = item.get("allowed_tools", [])
        read_only = item.get("read_only_tools", [])
        if not isinstance(allowed, list) or not all(isinstance(v, str) for v in allowed):
            raise ValueError(f"{name}.allowed_tools must be a string array")
        if not isinstance(read_only, list) or not all(isinstance(v, str) for v in read_only):
            raise ValueError(f"{name}.read_only_tools must be a string array")
        if not set(read_only).issubset(set(allowed)):
            raise ValueError(f"{name}.read_only_tools must be a subset of allowed_tools")
        header_env = item.get("header_env", {})
        if not isinstance(header_env, dict):
            raise ValueError(f"{name}.header_env must map header names to environment variable names")
        headers = {}
        for header, env_name in header_env.items():
            value = os.getenv(str(env_name), "").strip()
            if value:
                headers[str(header)] = value
        names.add(name)
        configs.append(MCPServerConfig(
            name=name, url=url, headers=headers,
            allowed_tools=frozenset(allowed), read_only_tools=frozenset(read_only),
        ))
    return configs


def _tool_dict(tool: Any, server: MCPServerConfig) -> dict:
    return {
        "server": server.name,
        "name": tool.name,
        "description": tool.description or "",
        "input_schema": tool.inputSchema or {},
        "autonomous_read_only": tool.name in server.read_only_tools,
        "allowed": tool.name in server.allowed_tools,
    }


async def _discover_one(server: MCPServerConfig) -> list[dict]:
    async with asyncio.timeout(30):
        async with streamablehttp_client(server.url, headers=server.headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                response = await session.list_tools()
                return [_tool_dict(tool, server) for tool in response.tools]


async def _call_one(server: MCPServerConfig, tool_name: str, arguments: dict) -> Any:
    async with asyncio.timeout(60):
        async with streamablehttp_client(server.url, headers=server.headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                response = await session.call_tool(tool_name, arguments=arguments)
                if getattr(response, "isError", False):
                    raise RuntimeError(f"Remote MCP tool {server.name}.{tool_name} returned an error")
                structured = getattr(response, "structuredContent", None)
                if structured is not None:
                    return structured
                blocks = []
                for block in getattr(response, "content", []) or []:
                    if getattr(block, "type", "") == "text":
                        blocks.append(block.text)
                return "\n".join(blocks)


def discover_capabilities() -> dict:
    """Discover tools on configured servers; report per-server errors without hiding gaps."""
    configs = load_server_configs()
    tools, errors = [], []
    for server in configs:
        try:
            tools.extend(asyncio.run(_discover_one(server)))
        except Exception as exc:
            errors.append({"server": server.name, "error": str(exc)[:500]})
    return {
        "configured_servers": len(configs),
        "discovered_tools": tools,
        "errors": errors,
        "autonomous_policy": "Only tools explicitly listed in read_only_tools may be invoked autonomously.",
    }


def invoke_read_only_tool(server_name: str, tool_name: str, arguments: dict) -> Any:
    """Invoke a configured, explicitly allowlisted read-only MCP tool."""
    matches = [s for s in load_server_configs() if s.name == server_name]
    if not matches:
        raise ValueError(f"Unknown MCP server: {server_name}")
    server = matches[0]
    if tool_name not in server.allowed_tools or tool_name not in server.read_only_tools:
        raise PermissionError(f"{server_name}.{tool_name} is not allowlisted for autonomous read-only use")
    if not isinstance(arguments, dict):
        raise ValueError("MCP tool arguments must be an object")
    return asyncio.run(_call_one(server, tool_name, arguments))


def choose_search_tool(discovered: list[dict]) -> dict | None:
    """Choose the strongest explicitly read-only search capability."""
    candidates = [
        tool for tool in discovered
        if tool.get("autonomous_read_only")
        and re.search(r"\b(search|web|browse|query|lookup)\b", f"{tool.get('name', '')} {tool.get('description', '')}", re.I)
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda t: (
        0 if "search" in t.get("name", "").lower() else 1,
        0 if "web" in t.get("name", "").lower() else 1,
        t.get("server", ""),
        t.get("name", ""),
    ))
    return candidates[0]


def build_search_arguments(tool: dict, query: str, limit: int) -> dict:
    """Map a search query and result cap onto the advertised JSON input schema."""
    schema = tool.get("input_schema") or {}
    properties = schema.get("properties") or {}
    args = {}
    query_names = ("query", "q", "search_query", "search_term", "keywords", "text")
    limit_names = ("limit", "max_results", "num_results", "count", "top_k")
    for name in query_names:
        if name in properties:
            args[name] = query
            break
    else:
        raise ValueError(f"Cannot identify a query field in the advertised schema for {tool['name']}")
    for name in limit_names:
        if name in properties:
            args[name] = limit
            break
    return args


def normalize_search_results(payload: Any) -> list[dict]:
    """Normalize common MCP search response shapes without treating them as verified evidence."""
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            return [{"title": "MCP search response", "url": "", "content": payload[:12000]}]
    if isinstance(payload, dict):
        candidates = None
        for key in ("results", "items", "organic", "search_results", "data", "result"):
            value = payload.get(key)
            if isinstance(value, list):
                candidates = value
                break
            if isinstance(value, dict):
                nested = normalize_search_results(value)
                if nested:
                    candidates = nested
                    break
        if candidates is None:
            candidates = [payload]
    elif isinstance(payload, list):
        candidates = payload
    else:
        return []
    normalized = []
    for item in candidates:
        if isinstance(item, str):
            normalized.append({"title": "MCP search result", "url": "", "content": item[:12000]})
            continue
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or item.get("link") or item.get("href") or "").strip()
        if url and not url.startswith(("https://", "http://")):
            url = ""
        content = item.get("content") or item.get("snippet") or item.get("description") or item.get("text") or ""
        normalized.append({
            "title": str(item.get("title") or item.get("name") or "Untitled source")[:500],
            "url": url[:2000],
            "content": str(content)[:12000],
            "published_date": str(item.get("published_date") or item.get("date") or "")[:100],
        })
    return normalized


def choose_inspection_tool(discovered: list[dict]) -> dict | None:
    """Choose a read-only page-fetch tool whose advertised schema accepts a URL."""
    candidates = []
    url_names = {"url", "uri", "source_url", "page_url", "target_url", "link"}
    for tool in discovered:
        if not tool.get("autonomous_read_only"):
            continue
        properties = (tool.get("input_schema") or {}).get("properties") or {}
        if not url_names.intersection(properties):
            continue
        label = f"{tool.get('name', '')} {tool.get('description', '')}"
        if not re.search(r"\b(fetch|read|open|browse|visit|crawl|page|url|webpage)\b", label, re.I):
            continue
        candidates.append(tool)
    candidates.sort(key=lambda t: (
        0 if re.search(r"fetch|read", t.get("name", ""), re.I) else 1,
        t.get("server", ""),
        t.get("name", ""),
    ))
    return candidates[0] if candidates else None


def build_inspection_arguments(tool: dict, url: str) -> dict:
    """Build arguments only for fields explicitly advertised by the remote tool."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Only absolute public HTTP(S) source URLs without embedded credentials are supported")
    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith((".localhost", ".local", ".internal")):
        raise ValueError("Local and internal source URLs are not eligible for inspection")
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        address = None
    if address and (not address.is_global or address.is_multicast or address.is_reserved):
        raise ValueError("Non-public IP addresses are not eligible for source inspection")
    properties = (tool.get("input_schema") or {}).get("properties") or {}
    url_field = next((name for name in ("url", "uri", "source_url", "page_url", "target_url", "link") if name in properties), None)
    if not url_field:
        raise ValueError(f"Inspection tool {tool.get('name')} does not advertise a URL input")
    args = {url_field: url}
    for name in ("max_chars", "max_length", "max_content_length", "char_limit"):
        if name in properties:
            args[name] = 40000
            break
    for name in ("timeout", "timeout_seconds"):
        if name in properties:
            args[name] = 30
            break
    return args


def normalize_page_content(payload: Any) -> dict:
    """Normalize page-fetch output while preserving the distinction between fetched and verified."""
    if isinstance(payload, str):
        try:
            decoded = json.loads(payload)
        except json.JSONDecodeError:
            return {"title": "", "final_url": "", "content": payload[:40000]}
        payload = decoded
    if isinstance(payload, dict):
        for key in ("result", "data", "page", "document"):
            nested = payload.get(key)
            if isinstance(nested, (dict, str)):
                normalized = normalize_page_content(nested)
                if normalized["content"]:
                    return normalized
        title = payload.get("title") or payload.get("name") or ""
        final_url = payload.get("final_url") or payload.get("url") or payload.get("source_url") or ""
        content = payload.get("content") or payload.get("text") or payload.get("markdown") or payload.get("body") or payload.get("extracted_text") or ""
        if isinstance(content, (dict, list)):
            content = json.dumps(content, ensure_ascii=False)
        return {
            "title": str(title)[:500],
            "final_url": str(final_url)[:2000],
            "content": str(content)[:40000],
        }
    return {"title": "", "final_url": "", "content": str(payload)[:40000] if payload is not None else ""}


class MCPToolPageInspector:
    """Reusable page inspector that discovers its remote capability once per batch."""

    def __init__(self):
        report = discover_capabilities()
        self.tool = choose_inspection_tool(report["discovered_tools"])
        if not self.tool:
            errors = report.get("errors") or []
            detail = f"; connection errors: {errors}" if errors else ""
            raise CapabilityUnavailable(
                "No configured read-only MCP page-inspection capability is available. "
                "Configure a tool with a URL input in NEXUS_MCP_SERVERS.read_only_tools."
                + detail
            )
        self.name = f"mcp:{self.tool['server']}.{self.tool['name']}"

    def inspect(self, url: str) -> dict:
        arguments = build_inspection_arguments(self.tool, url)
        payload = invoke_read_only_tool(self.tool["server"], self.tool["name"], arguments)
        page = normalize_page_content(payload)
        if not page["content"].strip():
            raise RuntimeError("The configured MCP inspection tool returned no readable page content")
        final_url = page["final_url"] or url
        build_inspection_arguments(self.tool, final_url)
        return {
            "provider": self.name,
            "inspection_status": "INSPECTED",
            "title": page["title"],
            "final_url": final_url,
            "content": page["content"],
            "verification_note": "Page content was retrieved; factual claims have not been independently verified.",
        }


def inspect_source_url(url: str) -> dict:
    """Fetch one source through a configured, explicitly read-only MCP capability."""
    return MCPToolPageInspector().inspect(url)
