"""Alert feed simulator: plays the role of the monitoring system.
Sends the current alert of each faulty server to the API at a steady pace, like a real
monitoring tool would, so nobody has to click buttons.

    python simulate_alerts.py                 # one pass over all faulty servers, 45 s apart
    python simulate_alerts.py --loop          # keep going until Ctrl+C
    python simulate_alerts.py --interval 60   # slower (safer for free-tier limits)
Run from the project root (next to run_scenarios.py) with the API already running.
"""
import argparse, random, time
import requests
from run_scenarios import build_cases      # same alert selection as the accuracy test

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8000/alerts")
ap.add_argument("--interval", type=float, default=45, help="seconds between alerts")
ap.add_argument("--loop", action="store_true")
ap.add_argument("--shuffle", action="store_true", help="random order")
a = ap.parse_args()

cases = build_cases()
if not cases:
    raise SystemExit("No faulty servers found. Run python generate_data.py first.")
n = 0
try:
    while True:
        batch = random.sample(cases, len(cases)) if a.shuffle else cases
        for c in batch:
            al = dict(c["alert"])
            al["alert_id"] = f"SIM-{n+1}"
            r = requests.post(a.url, json=al, timeout=10)
            n += 1
            print(f"[{n}] sent {al['server_id']} {al['metric']}={al['value']} ({al['severity']}) "
                  f"-> incident {r.json().get('incident_id')}  (expected: {c['expected']})")
            time.sleep(a.interval)
        if not a.loop:
            break
except KeyboardInterrupt:
    print("\nstopped")