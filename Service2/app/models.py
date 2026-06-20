from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from .database import Base

class Analytics(Base):
    __tablename__ = "analytics"

    id              = Column(Integer, primary_key=True, index=True)
    device_id       = Column(String(50), index=True, nullable=False)
    avg_temperature = Column(Float)
    avg_humidity    = Column(Float)
    min_temperature = Column(Float)
    max_temperature = Column(Float)
    reading_count   = Column(Integer)
    received_at     = Column(DateTime, default=datetime.utcnow)