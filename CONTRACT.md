# CONTRACT.md – OpsGenie-Lite (draft by Person 2, all three must agree – task 0.3)

## Root causes (final, from Person 1)
`cooling_failure, runaway_process, disk_degradation, network_congestion, memory_leak` (+ `unknown` from the agent)

## Tools (names and argument names must NOT change)
| Tool | Args | Returns | Owner |
|---|---|---|---|
| get_server_status | server_id | `{server_id, temp_c, cpu_pct, mem_pct, disk_errors, net_latency_ms, performance}` or `{error}` | Person 1 (done) |
| get_recent_alerts | server_id, minutes=30 | `[{timestamp, metric, value, severity}]` oldest first | Person 1 (done) |
| query_incident_history | symptoms, limit=5 | `[{incident_id, symptoms, root_cause, fix, match_score}]` | Person 1 (done) |
| send_notification | severity, message | `{sent: bool}` | Person 3 (pending; stub in agent/tools.py) |

Metrics: `temp_c, cpu_pct, mem_pct, disk_errors, net_latency_ms`. Severity: `low|medium|high`.

## Alert (input to the agent / POST /alerts)
`{alert_id, server_id, metric, value, severity, timestamp}`

## Agent function (Person 2 -> Person 3)
`run_triage(alert: dict) -> {root_cause, confidence (0-1), evidence: [str], recommended_action: str, parse_ok: bool, tool_calls: [str], seconds: float}`
Slow (5-60 s). The API must call it in a background task / thread, not block the request.

## Plugging in real tools (task 2.8)
`tools_real.py` wraps Person 1's `tools.py` (run `python generate_data.py` once to create `data/opsgenie.db`).
