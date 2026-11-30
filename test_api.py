import requests
import json
from datetime import datetime, timedelta

# 1. Pick a time tomorrow at 10:00 AM
tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
appt_date = tomorrow.isoformat()

# 2. The data payload
payload = {
    "patient_id": 801,      # Assuming Patient 1 exists
    "doctor_id": 9,       # Assuming Doctor 1 exists
    "service_id": 9,      # Assuming Service 1 exists (and Doctor 1 provides it)
    "appointment_date": appt_date
}

print(f"Attempting to book: {appt_date}")
response = requests.post("http://127.0.0.1:5000/api/appointments/", json=payload)

print(f"Status Code: {response.status_code}")
print(json.dumps(response.json(), indent=2))