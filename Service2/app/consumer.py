import pika, json, os, time
from datetime import datetime
from .database import SessionLocal
from . import models


def _save_to_db(data: dict):
    """Čuva primljenu agregaciju u analytics_db."""
    db = SessionLocal()
    try:
        record = models.Analytics(
            device_id=data["device_id"],
            avg_temperature=data.get("avg_temperature", 0),
            avg_humidity=data.get("avg_humidity", 0),
            min_temperature=data.get("min_temperature", 0),
            max_temperature=data.get("max_temperature", 0),
            reading_count=data.get("reading_count", 0),
        )
        db.add(record)
        db.commit()
        print(f"✓ Sačuvana analitika za uređaj: {data['device_id']}")
    except Exception as exc:
        db.rollback()
        print(f"✗ Greška pri čuvanju: {exc}")
    finally:
        db.close()


def consume_messages():
    """
    Pokreće se u pozadinskoj niti.
    Kontinuirano konzumira poruke sa RabbitMQ reda 'sensor_aggregations'.
    Ako veza padne, automatski se ponovo pokušava konekcija.
    """
    host = os.getenv("RABBITMQ_HOST", "rabbitmq")
    user = os.getenv("RABBITMQ_USER", "admin")
    pwd  = os.getenv("RABBITMQ_PASS", "admin")

    while True:
        try:
            credentials = pika.PlainCredentials(user, pwd)
            params = pika.ConnectionParameters(
                host=host,
                credentials=credentials,
                heartbeat=600,
                blocked_connection_timeout=300,
            )
            connection = pika.BlockingConnection(params)
            channel    = connection.channel()
            channel.queue_declare(queue="sensor_aggregations", durable=True)
            channel.basic_qos(prefetch_count=1)

            def on_message(ch, method, properties, body):
                try:
                    data = json.loads(body)
                    print(f"Primljena poruka: {data}")
                    _save_to_db(data)
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                except Exception as exc:
                    print(f"✗ Greška u obradi poruke: {exc}")
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

            channel.basic_consume(queue="sensor_aggregations",
                                  on_message_callback=on_message)
            print("Consumer pokrenut. Čekam poruke...")
            channel.start_consuming()

        except pika.exceptions.AMQPConnectionError as exc:
            print(f"Greška konekcije sa RabbitMQ: {exc}. Pokušavam ponovo za 5s...")
            time.sleep(5)
        except Exception as exc:
            print(f"Neočekivana greška: {exc}. Pokušavam ponovo za 5s...")
            time.sleep(5)