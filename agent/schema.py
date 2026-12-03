"""Shared data shapes. Keep in sync with CONTRACT.md."""
from typing import List, Literal
from pydantic import BaseModel, Field

# Final 5 root causes from Person 1 (generate_data.py).
ROOT_CAUSES = [
    "cooling_failure",
    "runaway_process",
    "disk_degradation",
    "network_congestion",
    "memory_leak",
]
RootCause = Literal[
    "cooling_failure", "runaway_process", "disk_degradation",
    "network_congestion", "memory_leak", "unknown",
]


class Alert(BaseModel):
    alert_id: str
    server_id: str
    metric: Literal["temp_c", "cpu_pct", "mem_pct", "disk_errors", "net_latency_ms"]
    value: float
    severity: Literal["low", "medium", "high"] = "medium"
    timestamp: str


class Diagnosis(BaseModel):
    root_cause: RootCause
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: List[str]
    recommended_action: str
