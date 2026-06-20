from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class SensorReadingCreate(BaseModel):
    device_id:   str
    temperature: float
    humidity:    float
    location:    Optional[str] = ""

class SensorReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:          int
    device_id:   str
    temperature: float
    humidity:    float
    location:    str
    timestamp:   datetime

class DeviceStats(BaseModel):
    device_id:       str
    avg_temperature: float
    avg_humidity:    float
    min_temperature: float
    max_temperature: float
    reading_count:   int