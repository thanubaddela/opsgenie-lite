from pydantic import BaseModel
from typing import Optional


class Alert(BaseModel):
    server_id: str
    metric: str            # temp | cpu | disk_errors
    value: float
    timestamp: Optional[str] = None
