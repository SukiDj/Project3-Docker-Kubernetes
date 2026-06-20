import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
import time

DB_USER     = os.getenv("DB_USER",     "iotuser")
DB_PASSWORD = os.getenv("DB_PASSWORD", "iotpassword")
DB_HOST     = os.getenv("DB_HOST",     "db1")
DB_NAME     = os.getenv("DB_NAME",     "iot_db")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:5432/{DB_NAME}"

engine       = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base         = declarative_base()

def wait_for_db():
    """Čeka da baza postane dostupna (važno za Docker startup redosled)"""
    for attempt in range(30):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("✓ Baza podataka (DB1) je dostupna!")
            return
        except Exception:
            print(f"  Čekam DB1... pokušaj {attempt + 1}/30")
            time.sleep(2)
    raise RuntimeError("DB1 nije dostupna nakon 60 sekundi")