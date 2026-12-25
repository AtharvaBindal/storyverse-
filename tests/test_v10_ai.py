"""Comprehensive automated tests for Storyverse V1.0: Master AI Integration Ready."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.database import SessionLocal
from app.services import ai_service
from app.services.ai_providers import BaseAIProvider, OpenAICompatibleProvider, ProviderError
import mcp_server


class MockAIProvider(BaseAIProvider):
    provider_name = "mock"

    def check_status(self):
        return {"provider": "mock", "available": True, "models": ["mock-1"], "message": "OK"}

    def list_models(self):
        return ["mock-1"]

    def generate(self, prompt: str, system_prompt: str = "", model: str = "", temperature: float = 0.7, max_tokens: int = 1024):
        assert "INSTRUCTION PRIORITY" in system_prompt
        return {"provider": "mock", "model": "mock-1", "text": f"[MOCK DRAFT] Generated scene honoring priority ({len(prompt)} chars prompt).", "done": True}


def test_v10_ai_providers_context_firewall_orchestrator_and_approval(client):
    # Setup universe, book, chapter, 3 characters, location, lore, events, knowledge
    uni = client.post("/api/universes", json={"name": "Aether AI Saga"}).json()
    proj = client.post("/api/projects", json={"title": "Book Zero", "universe_id": uni["id"], "project_type": "Novel"}).json()
    ch = client.post("/api/chapters", json={"project_id": proj["id"], "title": "Opening Act"}).json()
    client.put(f"/api/chapters/{ch['id']}/content", json={"prose_text": "Original chapter prose."})

    c1 = client.post("/api/characters", json={"full_name": "Kael", "universe_id": uni["id"]}).json()
    c2 = client.post("/api/characters", json={"full_name": "Lyra", "universe_id": uni["id"]}).json()
    c3 = client.post("/api/characters", json={"full_name": "Vex", "universe_id": uni["id"]}).json()
    loc = client.post("/api/locations", json={"name": "Astral Spire", "location_type": "Facility", "universe_id": uni["id"]}).json()
    ev_secret = client.post("/api/events", json={"name": "Secret Vault Opening", "universe_id": uni["id"]}).json()
    client.post("/api/relationships", json={"source_character_id": c1["id"], "target_character_id": c2["id"], "relationship_type": "Ally"})
    # Only Kael knows about the secret event!
    client.post("/api/knowledge-records", json={"character_id": c1["id"], "event_id": ev_secret["id"], "information_title": "Vault Key", "how_learned": "Witnessed", "is_accurate": "Accurate"})

    # 1. Privacy guard blocks external provider without explicit consent
    ext = OpenAICompatibleProvider("https://api.example.com/v1", external_consent_given=False)
    assert ext.check_status()["available"] is False
    try:
        ext.generate("secret story")
        assert False, "Expected ProviderError without external consent"
    except ProviderError:
        pass

    # 2. Ollama unavailable state degrades gracefully
    st = client.get("/api/ai/status")
    assert st.status_code == 200
    assert "available" in st.json() and "hardware_guidance" in st.json()

    # 3. Character Knowledge Firewall strictly withholds unlearned event from Lyra
    fw_kael = client.get(f"/api/ai/characters/{c1['id']}/knowledge-firewall").json()
    fw_lyra = client.get(f"/api/ai/characters/{c2['id']}/knowledge-firewall").json()
    assert len(fw_kael["knows"]) == 1
    assert all(e["event_id"] != ev_secret["id"] for e in fw_kael["withheld_unknown_events"])
    assert any(e["event_id"] == ev_secret["id"] for e in fw_lyra["withheld_unknown_events"])

    # 4. Character AI Profile preset saved without mutating canon
    prof = client.get(f"/api/ai/characters/{c1['id']}/profile?behavior_mode=Combat+Behaviour&save_label=Combat").json()
    assert prof["saved_profile_id"] is not None
    assert "KNOWLEDGE FIREWALL" in prof["compiled_instruction"]

    # 5. Token-budgeted Context Package flags over-budget instead of silently dropping canon
    pkg_small = client.post("/api/ai/context-package", json={
        "task_label": "Tiny budget check", "character_ids": [c1["id"], c2["id"], c3["id"]],
        "location_id": loc["id"], "chapter_id": ch["id"], "context_limit_tokens": 20,
    }).json()
    assert pkg_small["over_budget"] is True
    assert pkg_small["is_token_estimate_approx"] is True
    assert len(pkg_small["missing_info"]) >= 1

    # 6. Multi-character Master AI Orchestrator using MockAIProvider (non-canon until approved)
    sess = client.post("/api/ai/sessions", json={"name": "Act 1 Brainstorm", "mode": "master_ai", "chapter_id": ch["id"]}).json()
    with SessionLocal() as db:
        gen = ai_service.run_generation(db, {
            "mode": "master_ai", "session_id": sess["id"],
            "character_ids": [c1["id"], c2["id"], c3["id"]], "location_id": loc["id"], "chapter_id": ch["id"],
            "author_instructions": "Kael keeps the vault secret while Lyra senses danger.",
            "is_non_canon": True,
        }, provider_override=MockAIProvider())
    assert gen["is_canon"] is False
    assert "NON-CANON" in gen["canon_label"]
    assert "[MOCK DRAFT]" in gen["generated_text"]
    msgs = client.get(f"/api/ai/sessions/{sess['id']}/messages").json()
    assert len(msgs) == 2 and all(m["is_canon"] is False for m in msgs)

    # 7. Approval & Canon Write-Back requires confirm=true and archives prior draft first
    prop = client.post("/api/ai/proposals", json={
        "proposal_type": "add_to_chapter", "target_entity_type": "chapter", "target_entity_id": ch["id"],
        "title": "Approved Beat", "proposed_content": "New approved paragraph.",
    }).json()
    assert client.post(f"/api/ai/proposals/{prop['id']}/decide", json={"decision": "approved", "confirm": False}).status_code == 400
    dec = client.post(f"/api/ai/proposals/{prop['id']}/decide", json={"decision": "approved", "confirm": True}).json()
    assert dec["status"] == "approved"
    ch_after = client.get(f"/api/chapters/{ch['id']}").json()
    assert "Original chapter prose." in ch_after["content"]["prose_text"]
    assert "New approved paragraph." in ch_after["content"]["prose_text"]
    assert ch_after["revision_count"] >= 1  # Pre-AI-approval backup revision created!

    # 8. Standalone MCP server JSON-RPC 2.0 handshake & tool catalog
    init_resp = mcp_server.handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp["result"]["serverInfo"]["name"] == "storyverse-mcp"
    list_resp = mcp_server.handle_rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert len(list_resp["result"]["tools"]) == 16

    # 9. Schema v10 export check
    assert client.get("/api/data/export").json()["schema_version"] == 10
