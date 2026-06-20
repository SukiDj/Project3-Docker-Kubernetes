from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func
from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime
import pika, json, os

from . import models, schemas
from .database import engine, SessionLocal, Base, wait_for_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_db()
    Base.metadata.create_all(bind=engine)
    print("✓ Tabele kreirane (Service 1 spreman)")
    yield

app = FastAPI(
    title="IoT Data Collection Service",
    description="Service 1 – prima očitavanja senzora i šalje agregacije na RabbitMQ",
    version="1.0.0",
    lifespan=lifespan,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _rabbitmq_channel():
    credentials = pika.PlainCredentials(
        os.getenv("RABBITMQ_USER", "admin"),
        os.getenv("RABBITMQ_PASS", "admin"),
    )
    conn = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
            credentials=credentials,
            connection_attempts=5,
            retry_delay=2,
        )
    )
    ch = conn.channel()
    ch.queue_declare(queue="sensor_aggregations", durable=True)
    return conn, ch


def publish_aggregation(device_id: str):
    """Izračunava agregirane statistike za uređaj i šalje ih na RabbitMQ."""
    db = SessionLocal()
    try:
        rows = (
            db.query(models.SensorReading)
            .filter(models.SensorReading.device_id == device_id)
            .all()
        )
        if not rows:
            return

        temps  = [r.temperature for r in rows]
        humids = [r.humidity    for r in rows]

        message = {
            "device_id":       device_id,
            "avg_temperature": round(sum(temps)  / len(temps),  2),
            "avg_humidity":    round(sum(humids) / len(humids), 2),
            "min_temperature": round(min(temps), 2),
            "max_temperature": round(max(temps), 2),
            "reading_count":   len(rows),
            "timestamp":       datetime.utcnow().isoformat(),
        }

        conn, ch = _rabbitmq_channel()
        ch.basic_publish(
            exchange="",
            routing_key="sensor_aggregations",
            body=json.dumps(message),
            properties=pika.BasicProperties(delivery_mode=2),  # persistent
        )
        conn.close()
        print(f"✓ Objavljeno: agregacija za {device_id}")
    except Exception as exc:
        print(f"✗ Greška pri objavljivanju: {exc}")
    finally:
        db.close()



@app.get("/health", tags=["Status"])
def health():
    return {"status": "ok", "service": "service1", "time": datetime.utcnow()}


@app.post("/readings", response_model=schemas.SensorReadingResponse,
          status_code=201, tags=["Readings"])
def create_reading(
    body: schemas.SensorReadingCreate,
    bg: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Dodaj novo IoT očitavanje (simulacija POST stream-a sa senzora).
    Nakon upisa pozadinski se šalje agregacija na RabbitMQ.
    """
    record = models.SensorReading(**body.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    bg.add_task(publish_aggregation, body.device_id)
    return record


@app.get("/readings", response_model=List[schemas.SensorReadingResponse],
         tags=["Readings"])
def list_readings(
    device_id: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Dohvati sva očitavanja (opcioni filter po device_id)."""
    q = db.query(models.SensorReading)
    if device_id:
        q = q.filter(models.SensorReading.device_id == device_id)
    return q.order_by(models.SensorReading.timestamp.desc()).limit(limit).all()


@app.get("/readings/{reading_id}", response_model=schemas.SensorReadingResponse,
         tags=["Readings"])
def get_reading(reading_id: int, db: Session = Depends(get_db)):
    """Dohvati jedno očitavanje po ID-u."""
    obj = db.query(models.SensorReading).filter(
        models.SensorReading.id == reading_id
    ).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Očitavanje nije pronađeno")
    return obj


@app.get("/stats", response_model=List[schemas.DeviceStats], tags=["Statistics"])
def get_stats(db: Session = Depends(get_db)):
    """Statistike po uređaju (avg/min/max temperatura, broj merenja)."""
    rows = db.query(
        models.SensorReading.device_id,
        func.avg(models.SensorReading.temperature).label("avg_t"),
        func.avg(models.SensorReading.humidity).label("avg_h"),
        func.min(models.SensorReading.temperature).label("min_t"),
        func.max(models.SensorReading.temperature).label("max_t"),
        func.count(models.SensorReading.id).label("cnt"),
    ).group_by(models.SensorReading.device_id).all()

    return [
        schemas.DeviceStats(
            device_id=r.device_id,
            avg_temperature=round(float(r.avg_t), 2),
            avg_humidity=round(float(r.avg_h), 2),
            min_temperature=round(float(r.min_t), 2),
            max_temperature=round(float(r.max_t), 2),
            reading_count=r.cnt,
        )
        for r in rows
    ]