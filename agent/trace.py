"""Logging of every tool call and the reasoning trace (task 2.7)."""
import json
import logging
import os
import time
from langchain_core.callbacks import BaseCallbackHandler

log = logging.getLogger("opsgenie.agent")


class TraceHandler(BaseCallbackHandler):
    """Collects events in memory and appends them to a JSONL file."""

    def __init__(self, alert_id: str, path: str | None = None):
        self.alert_id, self.events = alert_id, []
        self.path = path or os.getenv("TRACE_FILE", "traces/agent_trace.jsonl")

    def _add(self, kind, **kw):
        ev = {"t": round(time.time(), 3), "alert_id": self.alert_id, "event": kind, **kw}
        self.events.append(ev)
        log.info("%s %s", kind, kw)
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, default=str) + "\n")

    def on_tool_start(self, serialized, input_str, **kw):
        self._add("tool_call", tool=(serialized or {}).get("name"), input=input_str)

    def on_tool_end(self, output, **kw):
        self._add("tool_result", output=str(getattr(output, "content", output))[:500])

    def on_tool_error(self, error, **kw):
        self._add("tool_error", error=str(error))

    def on_llm_end(self, response, **kw):
        try:
            msg = response.generations[0][0].message
            if msg.content:
                self._add("llm_reasoning", text=str(msg.content)[:500])
        except Exception:
            pass
