"""Runs the whole graph with a scripted fake model (no Ollama/API needed)."""
import json
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from agent.agent import build_agent, run_triage
from agent.tools import STUB_TOOLS

FINAL = json.dumps({"root_cause": "cooling_failure", "confidence": 0.9,
                    "evidence": ["fan_rpm=0", "temperature_c=91"], "recommended_action": "Replace fan"})


class ScriptedLLM(BaseChatModel):
    script: list
    i: int = 0

    @property
    def _llm_type(self): return "scripted"

    def bind_tools(self, tools, **kw): return self

    def _generate(self, messages, stop=None, run_manager=None, **kw):
        msg = self.script[min(self.i, len(self.script) - 1)]; self.i += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])


def call(name, args, cid):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": cid}])

ALERT = {"alert_id": "T1", "server_id": "srv-12", "metric": "temperature", "value": 91, "severity": "high"}


def test_agent_calls_tools_then_answers(tmp_path):
    llm = ScriptedLLM(script=[
        call("get_server_status", {"server_id": "srv-12"}, "1"),
        call("get_recent_alerts", {"server_id": "srv-12"}, "2"),
        call("query_incident_history", {"symptoms": "high temp, fan 0"}, "3"),
        AIMessage(content=FINAL)])
    r = run_triage(ALERT, agent=build_agent(llm, STUB_TOOLS), trace_path=str(tmp_path / "t.jsonl"))
    assert r["parse_ok"] and r["root_cause"] == "cooling_failure"
    assert r["tool_calls"][:3] == ["get_server_status", "get_recent_alerts", "query_incident_history"]
    assert (tmp_path / "t.jsonl").read_text().count("tool_call") == 3


def test_broken_json_uses_fallback(tmp_path):
    llm = ScriptedLLM(script=[AIMessage(content="I think it is the fan.")])
    r = run_triage(ALERT, agent=build_agent(llm, STUB_TOOLS), trace_path=str(tmp_path / "t.jsonl"))
    assert not r["parse_ok"] and r["root_cause"] == "unknown"
