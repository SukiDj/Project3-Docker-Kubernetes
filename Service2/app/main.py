from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime
import threading

from . import models, schemas
from .database import engine, SessionLocal, Base, wait_for_db
from .consumer import consume_messages


# ─── Startup / shutdown ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_db()
    Base.metadata.create_all(bind=engine)
    print("✓ Tabele kreirane (Service 2 spreman)")

    # Pokretanje RabbitMQ consumer-a u pozadinskoj niti
    t = threading.Thread(target=consume_messages, daemon=True)
    t.start()
    print("✓ Consumer nit pokrenuta")
    yield

app = FastAPI(
    title="Analytics Service",
    description="Service 2 – prima agregacije od Service 1 putem RabbitMQ i pruža analytics API",
    version="1.0.0",
    lifespan=lifespan,
)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health", tags=["Status"])
def health():
    return {"status": "ok", "service": "service2", "time": datetime.utcnow()}


@app.get("/analytics", response_model=List[schemas.AnalyticsResponse],
         tags=["Analytics"])
def list_analytics(
    device_id: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Sva primljena aggregirana merenja (opcioni filter po device_id)."""
    q = db.query(models.Analytics)
    if device_id:
        q = q.filter(models.Analytics.device_id == device_id)
    return q.order_by(models.Analytics.received_at.desc()).limit(limit).all()


@app.get("/analytics/latest", tags=["Analytics"])
def latest_per_device(db: Session = Depends(get_db)):
    """Poslednja agregacija za svaki uređaj."""
    subq = (
        db.query(
            models.Analytics.device_id,
            func.max(models.Analytics.received_at).label("latest"),
        )
        .group_by(models.Analytics.device_id)
        .subquery()
    )
    rows = db.query(models.Analytics).join(
        subq,
        (models.Analytics.device_id == subq.c.device_id)
        & (models.Analytics.received_at == subq.c.latest),
    ).all()
    return rows


@app.get("/analytics/summary", tags=["Analytics"])
def summary(db: Session = Depends(get_db)):
    """Ukupni pregled po uređaju: broj zapisa i prosečne vrednosti."""
    rows = db.query(
        models.Analytics.device_id,
        func.count(models.Analytics.id).label("total_records"),
        func.avg(models.Analytics.avg_temperature).label("overall_avg_temp"),
        func.avg(models.Analytics.avg_humidity).label("overall_avg_hum"),
    ).group_by(models.Analytics.device_id).all()

    return [
        {
            "device_id":            r.device_id,
            "total_records":        r.total_records,
            "overall_avg_temp":     round(float(r.overall_avg_temp), 2) if r.overall_avg_temp else 0,
            "overall_avg_humidity": round(float(r.overall_avg_hum),  2) if r.overall_avg_hum  else 0,
        }
        for r in rows
    ]