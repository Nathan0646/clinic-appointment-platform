from datetime import datetime
from app.db import get_db_connection


def parse_datetime(value):
    """Parse ISO 8601 or HTML datetime-local strings.
    Returns a naive datetime, or None if the value is invalid."""
    if not isinstance(value, str):
        return None
    try:
        value = value.replace('Z', '+00:00')
        if len(value) == 16:  # YYYY-MM-DDTHH:MM -> add seconds
            value += ":00"
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    return dt.replace(tzinfo=None)  # the DB stores local times without a timezone


def doctor_is_booked(cur, doctor_id, appt_dt, exclude_appointment_id=None):
    """True if the doctor already has a Scheduled appointment at this exact time."""
    query = (
        "SELECT 1 FROM Appointments "
        "WHERE DoctorID = ? AND AppointmentDate = ? AND Status = 'Scheduled'"
    )
    params = [doctor_id, appt_dt]
    if exclude_appointment_id is not None:
        query += " AND AppointmentID <> ?"
        params.append(exclude_appointment_id)
    cur.execute(query, params)
    return cur.fetchone() is not None


def validate_booking_data(data):
    """Returns a list of error messages. Empty list means valid."""
    errors = []

    required = ['patient_id', 'doctor_id', 'service_id', 'appointment_date']
    for field in required:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    if errors:
        return errors

    appt_dt = parse_datetime(data['appointment_date'])
    if appt_dt is None:
        return ["Invalid date format. Use ISO 8601 (e.g. 2026-12-01T14:30:00)"]

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM DoctorServices WHERE DoctorID = ? AND ServiceID = ?",
            (data['doctor_id'], data['service_id'])
        )
        if not cur.fetchone():
            errors.append("Selected doctor does not provide this service.")

        if doctor_is_booked(cur, data['doctor_id'], appt_dt):
            errors.append("This doctor is already booked at this exact time.")
    finally:
        conn.close()

    return errors