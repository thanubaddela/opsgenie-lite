"""Task 2.8: Person 1's real tools wrapped for the agent (same names/signatures).
send_notification stays a stub until Person 3's webhook exists."""
from langchain_core.tools import tool
from tools import get_server_status, get_recent_alerts, query_incident_history
from agent.tools import send_notification

REAL_TOOLS = [tool(get_server_status), tool(get_recent_alerts),
              tool(query_incident_history), send_notification]
