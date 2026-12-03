"""LangGraph ReAct agent (tasks 2.3, 2.4, 2.8)."""
import time
from .llm import get_llm
from .parser import parse_diagnosis
from .prompts import SYSTEM_PROMPT
from .trace import TraceHandler
from .tools import STUB_TOOLS


def get_tools():
    """Task 2.8: when Person 1/3 are ready, import the real tools here.
    Same names + signatures, so nothing else changes."""
    try:
        from tools_real import REAL_TOOLS  # optional module provided by teammates
        return REAL_TOOLS
    except ImportError:
        return STUB_TOOLS


def build_agent(llm=None, tools=None):
    try:  # LangChain / LangGraph 1.x (ReAct loop runs on LangGraph underneath)
        from langchain.agents import create_agent
        return create_agent(llm or get_llm(), tools or get_tools(), system_prompt=SYSTEM_PROMPT)
    except ImportError:  # older LangGraph 0.x
        from langgraph.prebuilt import create_react_agent
        return create_react_agent(llm or get_llm(), tools or get_tools(), prompt=SYSTEM_PROMPT)


def run_triage(alert: dict, agent=None, trace_path=None) -> dict:
    """alert -> {root_cause, confidence, evidence, recommended_action, parse_ok,
    tool_calls, seconds}. Never raises on model/parse trouble."""
    agent = agent or build_agent()
    handler = TraceHandler(alert.get("alert_id", "n/a"), trace_path)
    user_msg = (f"New alert: server={alert['server_id']}, metric={alert['metric']}, "
                f"value={alert['value']}, severity={alert.get('severity', 'medium')}, "
                f"time={alert.get('timestamp', 'now')}. Triage it.")
    t0 = time.time()
    cfg = {"callbacks": [handler], "recursion_limit": 12}
    for attempt in (1, 2):  # one automatic retry for API hiccups (e.g. Groq 400 'tool json')
        try:
            out = agent.invoke({"messages": [("user", user_msg)]}, config=cfg)
            result = parse_diagnosis(out["messages"][-1].content)
            if not result["parse_ok"]:  # model wrote broken JSON: ask once for a clean copy
                handler._add("retry_json", reason="unparseable final answer")
                out = agent.invoke({"messages": out["messages"] + [("user",
                    "Your last reply was not valid JSON. Reply again with ONLY the JSON object. "
                    "confidence must be a plain number such as 0.9.")]}, config=cfg)
                result = parse_diagnosis(out["messages"][-1].content)
            break
        except Exception as e:  # LLM down, rate limit, recursion limit, etc.
            handler._add("agent_error", error=str(e), attempt=attempt)
            result = parse_diagnosis("")
            result["evidence"] = [f"Agent error: {e}"]
    result["tool_calls"] = [e["tool"] for e in handler.events if e["event"] == "tool_call"]
    result["seconds"] = round(time.time() - t0, 2)
    return result
