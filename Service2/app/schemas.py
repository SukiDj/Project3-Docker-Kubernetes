from pydantic import BaseModel, ConfigDict
from datetime import datetime

class AnalyticsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:              int
    device_id:       str
    avg_temperature: float
    avg_humidity:    float
    min_temperature: float
    max_temperature: float
    reading_count:   int
    received_at:     datetime