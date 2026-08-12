from typing import Literal

from pydantic import BaseModel

from app.schemas.incident import IncidentRead
from app.schemas.metric import MetricRead


class MetricEvent(BaseModel):
    type: Literal["metric"] = "metric"
    payload: MetricRead


class IncidentEvent(BaseModel):
    type: Literal["incident"] = "incident"
    payload: IncidentRead
