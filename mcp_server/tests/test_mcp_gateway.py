import json
import unittest
from unittest.mock import patch

from mcp_gateway import (
    build_search_arguments,
    choose_search_tool,
    load_server_configs,
    normalize_search_results,
    invoke_read_only_tool,
    choose_inspection_tool,
    build_inspection_arguments,
    normalize_page_content,
    MCPToolPageInspector,
)


class MCPGatewayTests(unittest.TestCase):
    def test_requires_https_and_explicit_read_only_allowlist(self):
        with self.assertRaises(ValueError):
            load_server_configs(json.dumps([{
                "name": "unsafe", "url": "http://example.org/mcp",
                "allowed_tools": ["search"], "read_only_tools": ["search"],
            }]))
        with self.assertRaises(ValueError):
            load_server_configs(json.dumps([{
                "name": "bad-policy", "url": "https://example.org/mcp",
                "allowed_tools": ["search"], "read_only_tools": ["write"],
            }]))

    def test_builds_arguments_from_advertised_schema(self):
        tool = {
            "name": "search_web",
            "input_schema": {"properties": {
                "search_query": {"type": "string"},
                "max_results": {"type": "integer"},
            }},
        }
        self.assertEqual(
            build_search_arguments(tool, "quantum computing", 7),
            {"search_query": "quantum computing", "max_results": 7},
        )

    def test_only_selects_autonomous_read_only_search_tools(self):
        tools = [
            {"server": "one", "name": "delete_records", "description": "Search and delete",
             "autonomous_read_only": False},
            {"server": "two", "name": "search_web", "description": "Search the public web",
             "autonomous_read_only": True},
        ]
        self.assertEqual(choose_search_tool(tools)["name"], "search_web")

    def test_normalizes_common_search_response_shapes(self):
        results = normalize_search_results({
            "results": [{
                "title": "Source", "link": "https://example.org/a",
                "snippet": "Relevant excerpt",
            }]
        })
        self.assertEqual(results[0]["url"], "https://example.org/a")
        self.assertEqual(results[0]["content"], "Relevant excerpt")

    def test_rejects_tools_not_in_autonomous_allowlist(self):
        config = [{
            "name": "research",
            "url": "https://research.example/mcp",
            "allowed_tools": ["search_web", "send_email"],
            "read_only_tools": ["search_web"],
        }]
        with patch.dict("os.environ", {"NEXUS_MCP_SERVERS": json.dumps(config)}):
            with self.assertRaises(PermissionError):
                invoke_read_only_tool("research", "send_email", {"to": "someone@example.org"})

    def test_selects_only_allowlisted_page_fetch_tools(self):
        tools = [
            {"name": "delete_page", "description": "Fetch page then delete it",
             "autonomous_read_only": False, "input_schema": {"properties": {"url": {"type": "string"}}}},
            {"name": "fetch_page", "description": "Fetch webpage content",
             "autonomous_read_only": True, "input_schema": {"properties": {"url": {"type": "string"}}}},
            {"name": "search_web", "description": "Search web",
             "autonomous_read_only": True, "input_schema": {"properties": {"query": {"type": "string"}}}},
        ]
        self.assertEqual(choose_inspection_tool(tools)["name"], "fetch_page")

    def test_builds_source_inspection_arguments_from_schema(self):
        tool = {"name": "read_url", "input_schema": {"properties": {
            "source_url": {"type": "string"}, "max_chars": {"type": "integer"}
        }}}
        self.assertEqual(
            build_inspection_arguments(tool, "https://example.org/page"),
            {"source_url": "https://example.org/page", "max_chars": 40000},
        )

    def test_rejects_local_and_private_source_urls(self):
        tool = {"name": "fetch_page", "input_schema": {"properties": {"url": {"type": "string"}}}}
        for url in ("http://localhost/admin", "http://127.0.0.1/private", "http://192.168.1.5/"):
            with self.assertRaises(ValueError):
                build_inspection_arguments(tool, url)

    def test_normalizes_page_content_without_claiming_verification(self):
        page = normalize_page_content({
            "title": "Research page", "url": "https://example.org/page",
            "markdown": "# Evidence\\nA full page body",
        })
        self.assertEqual(page["title"], "Research page")
        self.assertIn("A full page body", page["content"])

    def test_page_inspector_uses_discovered_read_only_tool(self):
        tool = {
            "server": "research", "name": "fetch_page",
            "autonomous_read_only": True,
            "input_schema": {"properties": {"url": {"type": "string"}}},
        }
        with patch("mcp_gateway.discover_capabilities", return_value={
            "discovered_tools": [tool], "errors": [], "configured_servers": 1
        }), patch("mcp_gateway.invoke_read_only_tool", return_value={
            "title": "Page", "content": "Full page body"
        }) as invoke:
            inspector = MCPToolPageInspector()
            page = inspector.inspect("https://example.org/page")
        self.assertEqual(page["inspection_status"], "INSPECTED")
        self.assertEqual(page["content"], "Full page body")
        invoke.assert_called_once_with("research", "fetch_page", {"url": "https://example.org/page"})

    def test_page_inspector_rejects_non_public_redirect_destination(self):
        tool = {
            "server": "research", "name": "fetch_page",
            "autonomous_read_only": True,
            "input_schema": {"properties": {"url": {"type": "string"}}},
        }
        with patch("mcp_gateway.discover_capabilities", return_value={
            "discovered_tools": [tool], "errors": [], "configured_servers": 1
        }), patch("mcp_gateway.invoke_read_only_tool", return_value={
            "title": "Redirected", "url": "http://127.0.0.1/admin", "content": "Sensitive"
        }):
            inspector = MCPToolPageInspector()
            with self.assertRaises(ValueError):
                inspector.inspect("https://example.org/page")

    def test_rejects_non_http_result_urls(self):
        results = normalize_search_results([{
            "title": "Bad", "url": "file:///etc/passwd", "content": "no"
        }])
        self.assertEqual(results[0]["url"], "")


if __name__ == "__main__":
    unittest.main()
