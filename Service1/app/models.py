from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from .database import Base

class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id         = Column(Integer, primary_key=True, index=True)
    device_id  = Column(String(50), index=True, nullable=False)
    temperature = Column(Float, nullable=False)
    humidity   = Column(Float, nullable=False)
    location   = Column(String(100), default="")
    timestamp  = Column(DateTime, default=datetime.utcnow)