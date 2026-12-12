# OpsGenie-Lite

An agentic AI assistant for data center incident triage.

When an alert arrives (temperature spike, CPU overload, disk errors, memory or
network problems), an LLM agent decides for itself which tools to call: it checks
the server's current status, reads recent alerts and searches past incidents for
similar symptoms. It then returns a structured diagnosis (root cause, confidence,
evidence and a recommended action).

## How it works
Alert -> LLM agent (LangGraph, tool calling) -> tools -> JSON diagnosis

Tools used by the agent:
- `get_server_status` - current health of a server
- `get_recent_alerts` - alerts raised on a server in the last N minutes
- `query_incident_history` - similar past incidents with their root cause and fix
- `send_notification` - posts a Discord message for high-severity incidents

Root causes: cooling_failure, runaway_process, disk_degradation, network_congestion, memory_leak.

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python generate_data.py            # creates data/opsgenie.db (synthetic alerts and incidents)
cp .env.example .env               # add your own LLM key; never commit .env
```

By default `.env` uses Ollama (`llama3.1:8b`), so Ollama must be running locally.
To use an API instead, set `LLM_PROVIDER=openai_compatible` and add `OPENAI_API_KEY`.

## Run
```bash
pytest                      # tests, no LLM needed
python run_demo.py          # triage one alert
python run_scenarios.py     # accuracy table on 8 alerts -> scenario_results.csv
```

## Run the API
```bash
uvicorn api.main:app --reload      # then open http://localhost:8000/docs
```
`POST /alerts` replies at once with an `incident_id`. The agent runs in the
background; poll `GET /incidents/{incident_id}` until `status` is `done`.
Notifications need `WEBHOOK_TYPE` and `WEBHOOK_URL` in `.env`.

Example alert:
```bash
curl -X POST http://127.0.0.1:8000/alerts -H "Content-Type: application/json" \
  -d '{"alert_id":"T-1","server_id":"srv-02","metric":"temp_c","value":97.0,"severity":"high","timestamp":"2026-12-12T10:00:00"}'
curl http://127.0.0.1:8000/incidents
```

With Docker: `docker compose up --build`

## Project structure
- `agent/` - LLM setup, prompt, LangGraph agent, JSON parser, tracing
- `tools.py`, `generate_data.py` - data generator and the real tools
- `tools_real.py` - plugs the real tools into the agent
- `run_scenarios.py` - evaluation script
- `CONTRACT.md` - tool signatures and data formats shared by the team
- `api/` - FastAPI app, Discord notifications and report storage
- `tests/` - unit and API tests
- `correlation.py` - correlation analysis between alert metrics
- `Dockerfile`, `docker-compose.yml` - container setup

## Tech
Python, LangChain/LangGraph, SQLite, FastAPI
