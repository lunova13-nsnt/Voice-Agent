import json
import time
from typing import Optional

# In-memory store (works without Redis for now)
_sessions = {}

class SessionMemory:
    TTL = 3600  # 1 hour

    async def get_context(self, session_id: str) -> dict:
        entry = _sessions.get(session_id)
        if not entry:
            return self._default_context()
        # Check TTL
        if time.time() - entry["created_at"] > self.TTL:
            del _sessions[session_id]
            return self._default_context()
        return entry["data"]

    async def update_context(self, session_id: str, context: dict):
        if session_id not in _sessions:
            _sessions[session_id] = {"created_at": time.time(), "data": context}
        else:
            _sessions[session_id]["data"] = context

    async def add_message(self, session_id: str, role: str, content: str):
        context = await self.get_context(session_id)
        context["messages"].append({"role": role, "content": content})
        context["messages"] = context["messages"][-10:]  # keep last 10
        await self.update_context(session_id, context)

    async def clear_session(self, session_id: str):
        _sessions.pop(session_id, None)

    def _default_context(self) -> dict:
        return {
            "messages": [],
            "current_intent": None,
            "language": "en",
            "patient_id": None
        }