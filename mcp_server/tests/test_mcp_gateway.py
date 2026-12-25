import json
import unittest
from unittest.mock import patch

from mcp_gateway import (
    build_search_arguments,
    choose_search_tool,
    load_server_configs,
    normalize_search_results,
    invoke_read_only_tool,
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

    def test_rejects_non_http_result_urls(self):
        results = normalize_search_results([{
            "title": "Bad", "url": "file:///etc/passwd", "content": "no"
        }])
        self.assertEqual(results[0]["url"], "")


if __name__ == "__main__":
    unittest.main()
