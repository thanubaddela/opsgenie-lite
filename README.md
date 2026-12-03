# OpsGenie-Lite – Agent (Person 2)

```bash
pip install -r requirements.txt
cp .env.example .env        # choose Ollama or an API key
pytest                      # no LLM needed
python run_demo.py          # real LLM call with stub tools
```
Files: `agent/tools.py` (2.1, 2.2) · `agent/llm.py` (2.3) · `agent/agent.py` (2.4, 2.8) · `agent/prompts.py` (2.5)
· `agent/parser.py` (2.6) · `agent/trace.py` (2.7) · `CONTRACT.md` (0.3).
Traces are written to `traces/agent_trace.jsonl` (one JSON line per tool call / result / reasoning).

## With Person 1's data and tools
```bash
python generate_data.py            # creates data/opsgenie.db
python run_demo.py                 # agent now uses the REAL tools (tools_real.py)
python run_scenarios.py --dry      # list test alerts
python run_scenarios.py            # accuracy table -> scenario_results.csv
```
