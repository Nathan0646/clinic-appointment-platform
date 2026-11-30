from datetime import datetime
from app.db import get_db_connection

def validate_booking_data(data):
    """Returns a list of error messages. Empty list means valid."""
    errors = []
    
    required = ['patient_id', 'doctor_id', 'service_id', 'appointment_date']
    for field in required:
        if field not in data:
            errors.append(f"Missing required field: {field}")
            
    if errors:
        return errors

    # Validate Date Format (Handles HTML datetime-local format)
    try:
        date_str = data['appointment_date'].replace('Z', '+00:00')
        # If the string is YYYY-MM-DDTHH:MM, append seconds so fromisoformat works
        if len(date_str) == 16:
            date_str += ":00"
        appt_dt = datetime.fromisoformat(date_str)
    except ValueError:
        errors.append("Invalid date format. Use ISO 8601 (e.g. 2024-05-20T14:30:00)")
        return errors

    conn = get_db_connection()
    cur = conn.cursor()
    
    # Validate Doctor provides this Service
    cur.execute(
        "SELECT 1 FROM DoctorServices WHERE DoctorID = ? AND ServiceID = ?",
        (data['doctor_id'], data['service_id'])
    )
    if not cur.fetchone():
        errors.append("Selected doctor does not provide this service.")
        
    # Validate Double Booking (Same doctor, same time)
    cur.execute(
        "SELECT 1 FROM Appointments "
        "WHERE DoctorID = ? AND AppointmentDate = ? AND Status = 'Scheduled'",
        (data['doctor_id'], appt_dt)
    )
    if cur.fetchone():
        errors.append("This doctor is already booked at this exact time.")
        
    conn.close()
    return errors