"""Standalone Read-Only MCP (Model Context Protocol) stdio server for Storyverse V1.0.

Speaks JSON-RPC 2.0 over stdin/stdout using ONLY Python's standard library.
Connects locally to Storyverse's loopback REST API (http://127.0.0.1:8765).
All tools are strictly READ-ONLY — canon changes always require author approval
inside Storyverse.

Usage:
    python backend/mcp_server.py
"""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from typing import Any

STORYVERSE_API = "http://127.0.0.1:8765"

TOOLS: list[dict[str, Any]] = [
    {"name": "list_universes", "description": "List all fictional universes.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "global_search", "description": "Search across all Storyverse modules using SQLite FTS5.", "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]}},
    {"name": "search_characters", "description": "Search characters by name, alias, species, or ability.", "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}},
    {"name": "get_character_profile", "description": "Get full structured character profile.", "inputSchema": {"type": "object", "properties": {"character_id": {"type": "integer"}}, "required": ["character_id"]}},
    {"name": "get_character_relationships", "description": "Get character relationships, family, and bloodlines.", "inputSchema": {"type": "object", "properties": {"character_id": {"type": "integer"}}, "required": ["character_id"]}},
    {"name": "get_character_knowledge", "description": "Get character's strict Knowledge Firewall (known vs withheld events).", "inputSchema": {"type": "object", "properties": {"character_id": {"type": "integer"}}, "required": ["character_id"]}},
    {"name": "search_locations", "description": "Search world locations and dimensions.", "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}},
    {"name": "search_lore", "description": "Search lore entries with canon status.", "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}},
    {"name": "search_events", "description": "Search timeline events.", "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}},
    {"name": "convert_story_time", "description": "Convert elapsed time between two fictional time systems.", "inputSchema": {"type": "object", "properties": {"conversion_id": {"type": "integer"}, "input_value": {"type": "number"}, "direction": {"type": "string"}}, "required": ["conversion_id", "input_value"]}},
    {"name": "search_chapters", "description": "Search chapters across projects.", "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}},
    {"name": "get_chapter", "description": "Get chapter details, synopsis, treatment, and scenes.", "inputSchema": {"type": "object", "properties": {"chapter_id": {"type": "integer"}}, "required": ["chapter_id"]}},
    {"name": "check_scene_continuity", "description": "Get chapter continuity preview and warnings.", "inputSchema": {"type": "object", "properties": {"chapter_id": {"type": "integer"}}, "required": ["chapter_id"]}},
    {"name": "get_continuity_warnings", "description": "List continuity issues with evidence.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "get_open_plot_threads", "description": "List tracked plot threads and mysteries.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "build_scene_context", "description": "Build a token-budgeted context package for a scene.", "inputSchema": {"type": "object", "properties": {"task_label": {"type": "string"}, "character_ids": {"type": "array", "items": {"type": "integer"}}, "location_id": {"type": "integer"}, "chapter_id": {"type": "integer"}}}},
]


def _api_call(path: str, method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
    url = f"{STORYVERSE_API}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    q = urllib.parse.quote(str(args.get("q", "")))
    if name == "list_universes":
        return _api_call("/api/universes")
    if name == "global_search":
        return _api_call(f"/api/global-search?q={q}")
    if name == "search_characters":
        return _api_call(f"/api/characters?search={q}")
    if name == "get_character_profile":
        return _api_call(f"/api/characters/{int(args['character_id'])}")
    if name == "get_character_relationships":
        return _api_call(f"/api/characters/{int(args['character_id'])}/connections")
    if name == "get_character_knowledge":
        return _api_call(f"/api/ai/characters/{int(args['character_id'])}/knowledge-firewall")
    if name == "search_locations":
        return _api_call(f"/api/locations?search={q}")
    if name == "search_lore":
        return _api_call(f"/api/lore?search={q}")
    if name == "search_events":
        return _api_call(f"/api/events?search={q}")
    if name == "convert_story_time":
        return _api_call("/api/time-conversions/calculate", method="POST", payload={
            "conversion_id": int(args["conversion_id"]),
            "input_value": float(args["input_value"]),
            "direction": str(args.get("direction", "forward")),
        })
    if name == "search_chapters":
        return _api_call(f"/api/chapters?search={q}")
    if name == "get_chapter":
        return _api_call(f"/api/chapters/{int(args['chapter_id'])}")
    if name == "check_scene_continuity":
        return _api_call(f"/api/chapters/{int(args['chapter_id'])}/continuity")
    if name == "get_continuity_warnings":
        return _api_call("/api/continuity/issues")
    if name == "get_open_plot_threads":
        return _api_call("/api/plot-threads")
    if name == "build_scene_context":
        return _api_call("/api/ai/context-package", method="POST", payload=args)
    raise ValueError(f"Unknown MCP tool: {name}")


def handle_rpc(msg: dict[str, Any]) -> dict[str, Any] | None:
    req_id = msg.get("id")
    method = msg.get("method", "")
    params = msg.get("params") or {}
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": req_id, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "storyverse-mcp", "version": "1.0.0"},
        }}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        try:
            out = dispatch_tool(params.get("name", ""), params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}}
    if req_id is None:
        return None
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
            resp = handle_rpc(msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
