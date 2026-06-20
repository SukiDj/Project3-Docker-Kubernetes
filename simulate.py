#!/usr/bin/env python3
"""
Simulacija IoT senzora – šalje 30 merenja na Service 1.
Pokretanje: python simulate.py
"""
import requests, random, time

BASE = "http://localhost:8001"

DEVICES = [
    {"device_id": "sensor-01", "location": "living-room"},
    {"device_id": "sensor-02", "location": "bedroom"},
    {"device_id": "sensor-03", "location": "kitchen"},
]

print("=" * 50)
print("  IoT simulacija pokrenuta")
print("=" * 50)

for i in range(10):
    for device in DEVICES:
        payload = {
            "device_id":   device["device_id"],
            "temperature": round(random.uniform(18.0, 28.0), 1),
            "humidity":    round(random.uniform(40.0, 75.0), 1),
            "location":    device["location"],
        }
        try:
            r = requests.post(f"{BASE}/readings", json=payload, timeout=5)
            if r.status_code == 201:
                d = r.json()
                print(f"✓ {d['device_id']:12s}  "
                      f"temp={d['temperature']}°C  "
                      f"hum={d['humidity']}%  "
                      f"id={d['id']}")
            else:
                print(f"✗ Status {r.status_code}: {r.text}")
        except Exception as e:
            print(f"✗ Greška: {e}")
    time.sleep(0.5)

print("\n" + "=" * 50)
print("Simulacija završena!")
print(f"Service 1 statistike : {BASE}/stats")
print(f"Service 2 analitike  : http://localhost:8002/analytics/summary")
print(f"Service 1 Swagger UI : {BASE}/docs")
print(f"Service 2 Swagger UI : http://localhost:8002/docs")
print(f"RabbitMQ UI          : http://localhost:15672  (admin/admin)")
print("=" * 50)