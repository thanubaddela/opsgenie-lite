import os, random, sqlite3
from datetime import datetime, timedelta

random.seed(42)
os.makedirs("data", exist_ok=True)
DB = os.path.join("data", "opsgenie.db")

SERVERS = [f"srv-{i:02d}" for i in range(1, 11)]
METRICS = ["temp_c", "cpu_pct", "mem_pct", "disk_errors", "net_latency_ms"]

NORMAL = {"temp_c": (40, 65), "cpu_pct": (10, 60), "mem_pct": (30, 65),
          "disk_errors": (0, 1), "net_latency_ms": (5, 30)}

PATTERNS = {
    "cooling_failure":    {**NORMAL, "temp_c": (88, 100), "cpu_pct": (85, 100)},
    "runaway_process":    {**NORMAL, "temp_c": (55, 72), "cpu_pct": (96, 100), "mem_pct": (60, 85)},
    "disk_degradation":   {**NORMAL, "disk_errors": (15, 60)},
    "network_congestion": {**NORMAL, "net_latency_ms": (150, 500)},
    "memory_leak":        {**NORMAL, "cpu_pct": (55, 80), "mem_pct": (92, 99)},
}

# Harder variants: signals overlap with another cause, but the true cause is still one of the 5.
HARD = {
    # swapping pushes CPU up too, but memory is the real problem (looks a bit like runaway_process)
    "memory_leak":      {**NORMAL, "cpu_pct": (85, 95), "mem_pct": (93, 99)},
    # fans fail but the server is lightly loaded: temperature high, CPU normal
    "cooling_failure":  {**NORMAL, "temp_c": (88, 98), "cpu_pct": (40, 60)},
    # failing disk makes I/O slow, so latency rises too (looks a bit like network_congestion)
    "disk_degradation": {**NORMAL, "disk_errors": (15, 40), "net_latency_ms": (110, 190)},
}

# (low, medium, high) thresholds that turn a reading into an alert
THRESH = {"temp_c": (70, 80, 90), "cpu_pct": (70, 85, 95), "mem_pct": (75, 85, 95),
          "disk_errors": (2, 5, 15), "net_latency_ms": (60, 100, 200)}

def severity(metric, v):
    low, med, high = THRESH[metric]
    return "high" if v >= high else "medium" if v >= med else "low" if v >= low else None

def reading(pattern):
    r = {}
    for m, (a, b) in pattern.items():
        r[m] = random.randint(a, b) if m == "disk_errors" else round(random.uniform(a, b), 1)
    return r

def performance(r):
    return "reduced" if any(severity(m, r[m]) == "high" for m in METRICS) else "normal"

INCIDENT_SYMPTOMS = {
    "cooling_failure": ["high temperature", "high CPU usage", "reduced performance",
                        "thermal throttling", "fan speed alarm"],
    "runaway_process": ["very high CPU usage", "normal temperature", "one process consuming CPU",
                        "slow response", "high load average"],
    "disk_degradation": ["disk errors", "disk read errors", "slow disk I/O",
                         "SMART warnings", "reduced performance"],
    "network_congestion": ["high network latency", "packet loss", "request timeouts",
                           "slow response", "normal CPU"],
    "memory_leak": ["high memory usage", "memory increasing steadily", "swap usage",
                    "slow response", "out of memory errors"],
}
FIXES = {
    "cooling_failure": ["check rack cooling", "move workload to another rack", "replace failed fan"],
    "runaway_process": ["kill the runaway process", "restart the service", "move workload"],
    "disk_degradation": ["replace the failing disk", "run disk diagnostics", "migrate data and schedule replacement"],
    "network_congestion": ["rebalance traffic", "check switch uplink", "limit bandwidth-heavy jobs"],
    "memory_leak": ["restart the leaking service", "increase memory limit", "deploy fix for the leak"],
}

con = sqlite3.connect(DB)
cur = con.cursor()
cur.executescript("""
DROP TABLE IF EXISTS alerts; DROP TABLE IF EXISTS server_status; DROP TABLE IF EXISTS incidents;
CREATE TABLE alerts(id INTEGER PRIMARY KEY, server_id TEXT, timestamp TEXT, metric TEXT,
                    value REAL, severity TEXT, event_id INTEGER, true_cause TEXT);
CREATE TABLE server_status(server_id TEXT PRIMARY KEY, temp_c REAL, cpu_pct REAL, mem_pct REAL,
                           disk_errors INTEGER, net_latency_ms REAL, performance TEXT, updated_at TEXT);
CREATE TABLE incidents(incident_id TEXT PRIMARY KEY, symptoms TEXT, root_cause TEXT, fix TEXT);
""")

# ---- alerts: 24 events per cause + 30 normal-noise events, 3 samples each ----
now = datetime.now()
events = [c for c in PATTERNS for _ in range(24)] + ["normal"] * 30
random.shuffle(events)
last = {}
for eid, cause in enumerate(events, 1):
    server = random.choice(SERVERS)
    start = now - timedelta(minutes=random.randint(30, 7 * 24 * 60))
    for k in range(3):                          # 3 samples, 5 minutes apart
        ts = (start + timedelta(minutes=5 * k)).isoformat(timespec="seconds")
        if cause == "normal":
            r = reading(NORMAL)
            if random.random() < 0.5:           # occasional harmless blip
                m = random.choice(["temp_c", "cpu_pct", "mem_pct"])
                r[m] = round(random.uniform(THRESH[m][0], THRESH[m][1] - 1), 1)
        else:
            r = reading(PATTERNS[cause])
        for m in METRICS:
            sev = severity(m, r[m])
            if sev:
                cur.execute("INSERT INTO alerts(server_id,timestamp,metric,value,severity,event_id,true_cause) "
                            "VALUES (?,?,?,?,?,?,?)", (server, ts, m, r[m], sev, eid, cause))
        if server not in last or ts > last[server][0]:
            last[server] = (ts, r)

# ---- scenario servers: the LATEST event on each server is fixed, so every root cause
# ---- (and some harder cases and healthy servers) is testable from the current status.
FINAL = {  # server: (true cause label, pattern)
    "srv-01": ("disk_degradation", PATTERNS["disk_degradation"]),
    "srv-02": ("cooling_failure", PATTERNS["cooling_failure"]),
    "srv-03": ("memory_leak", PATTERNS["memory_leak"]),
    "srv-04": ("runaway_process", PATTERNS["runaway_process"]),
    "srv-05": ("network_congestion", PATTERNS["network_congestion"]),
    "srv-06": ("normal", NORMAL),
    "srv-07": ("memory_leak", HARD["memory_leak"]),          # hard
    "srv-08": ("cooling_failure", HARD["cooling_failure"]),  # hard
    "srv-09": ("disk_degradation", HARD["disk_degradation"]),  # hard
    "srv-10": ("normal", NORMAL),
}
eid = len(events)
for server, (cause, pattern) in FINAL.items():
    eid += 1
    start = now - timedelta(minutes=15)         # later than every random event above
    for k in range(3):
        ts = (start + timedelta(minutes=5 * k)).isoformat(timespec="seconds")
        r = reading(pattern)
        for m in METRICS:
            sev = severity(m, r[m])
            if sev:
                cur.execute("INSERT INTO alerts(server_id,timestamp,metric,value,severity,event_id,true_cause) "
                            "VALUES (?,?,?,?,?,?,?)", (server, ts, m, r[m], sev, eid, cause))
        last[server] = (ts, r)

for s in SERVERS:                               # a status row for every server
    ts, r = last.get(s, (now.isoformat(timespec="seconds"), reading(NORMAL)))
    cur.execute("INSERT INTO server_status VALUES (?,?,?,?,?,?,?,?)",
                (s, r["temp_c"], r["cpu_pct"], r["mem_pct"], r["disk_errors"],
                 r["net_latency_ms"], performance(r), ts))

# ---- incident history: 8 per cause = 40 ----
n = 1
for cause, syms in INCIDENT_SYMPTOMS.items():
    for _ in range(8):
        chosen = syms[:2] + random.sample(syms[2:], random.randint(1, 2))
        cur.execute("INSERT INTO incidents VALUES (?,?,?,?)",
                    (f"inc-{n:02d}", ", ".join(chosen), cause, random.choice(FIXES[cause])))
        n += 1

con.commit()
for t in ["alerts", "server_status", "incidents"]:
    print(t, cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0], "rows")
con.close()