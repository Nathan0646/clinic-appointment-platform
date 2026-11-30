# app/routes/appointments.py
import pyodbc
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
from app.db import get_db_connection
from app.validators import validate_booking_data, parse_datetime, doctor_is_booked

bp = Blueprint('appointments', __name__, url_prefix='/api/appointments')

# 1. GET ALL APPOINTMENTS
@bp.route('/', methods=['GET'])
def list_appointments():
    date_filter = request.args.get('date')
    conn = get_db_connection()
    cur = conn.cursor()
    
    query = """
        SELECT a.AppointmentID, a.AppointmentDate, a.Status, 
               p.FirstName + ' ' + p.LastName AS PatientName,
               d.FirstName + ' ' + d.LastName AS DoctorName,
               s.ServiceName
        FROM Appointments a
        JOIN Patients p ON a.PatientID = p.PatientID
        JOIN Doctors d ON a.DoctorID = d.DoctorID
        JOIN Services s ON a.ServiceID = s.ServiceID
    """
    params = []
    if date_filter:
        query += " WHERE CAST(a.AppointmentDate AS DATE) = ?"
        params.append(date_filter)
    query += " ORDER BY a.AppointmentDate"
    
    cur.execute(query, params)
    
    # Custom serialization to avoid timezone shifting
    results = []
    for row in cur.fetchall():
        results.append({
            "AppointmentID": row[0],
            "AppointmentDate": row[1].strftime('%Y-%m-%dT%H:%M:%S'), # Send as local string
            "Status": row[2],
            "PatientName": row[3],
            "DoctorName": row[4],
            "ServiceName": row[5]
        })
    
    conn.close()
    return jsonify(results), 200

# 2. BOOK AN APPOINTMENT
@bp.route('/', methods=['POST'])
def book_appointment():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    errors = validate_booking_data(data)
    if errors:
        return jsonify({"errors": errors}), 422 

    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT Price FROM Services WHERE ServiceID = ?", data['service_id'])
    price_row = cur.fetchone()
    price = price_row[0] if price_row else 0.0

    try:
        # Fix the datetime string format for SQL Server
        appt_dt = parse_datetime(data['appointment_date'])

        cur.execute("""
            INSERT INTO Appointments (PatientID, DoctorID, ServiceID, AppointmentDate, Status, PriceAtBooking)
            OUTPUT INSERTED.AppointmentID
            VALUES (?, ?, ?, ?, 'Scheduled', ?)
        """, (
            data['patient_id'], data['doctor_id'], data['service_id'], 
            appt_dt, price
        ))
        
        new_id = cur.fetchone()[0]
        conn.commit()
        return jsonify({"message": "Appointment booked", "appointment_id": new_id}), 201

    except pyodbc.IntegrityError:
        conn.rollback()
        return jsonify({"error": "Database integrity error. Check if IDs exist."}), 400
    except Exception:
        conn.rollback()
        current_app.logger.exception("Failed to book appointment")
        return jsonify({"error": "Something went wrong while booking the appointment."}), 500
    finally:
        conn.close()

# 3. CANCEL AN APPOINTMENT
@bp.route('/<int:id>/cancel', methods=['PATCH'])
def cancel_appointment(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE Appointments SET Status = 'Cancelled' WHERE AppointmentID = ? AND Status = 'Scheduled'", (id,))
    if cur.rowcount == 0:
        conn.close()
        return jsonify({"error": "Appointment not found or cannot be cancelled."}), 404
    conn.commit()
    conn.close()
    return jsonify({"message": "Appointment cancelled"}), 200

# 4. RESCHEDULE AN APPOINTMENT
@bp.route('/<int:id>/reschedule', methods=['PATCH'])
def reschedule_appointment(id):
    data = request.get_json(silent=True)
    if not data or 'appointment_date' not in data:
        return jsonify({"error": "New appointment_date is required"}), 400

    new_dt = parse_datetime(data['appointment_date'])
    if new_dt is None:
        return jsonify({"errors": ["Invalid date format. Use ISO 8601 (e.g. 2026-12-01T14:30:00)"]}), 422

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT DoctorID FROM Appointments WHERE AppointmentID = ? AND Status = 'Scheduled'",
            (id,)
        )
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Appointment not found or cannot be rescheduled."}), 404

        if doctor_is_booked(cur, row[0], new_dt, exclude_appointment_id=id):
            return jsonify({"errors": ["This doctor is already booked at this exact time."]}), 422

        cur.execute(
            "UPDATE Appointments SET AppointmentDate = ? WHERE AppointmentID = ? AND Status = 'Scheduled'",
            (new_dt, id)
        )
        conn.commit()
        return jsonify({"message": "Appointment rescheduled"}), 200
    finally:
        conn.close()

# 5. GET ALL DOCTORS
@bp.route('/doctors', methods=['GET'])
def list_doctors():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT DoctorID, FirstName, LastName FROM Doctors")
    cols = [c[0] for c in cur.description]
    res = [dict(zip(cols, row)) for row in cur.fetchall()]
    conn.close()
    return jsonify(res), 200

# 6. GET ALL SERVICES
@bp.route('/services', methods=['GET'])
def list_services():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT ServiceID, ServiceName FROM Services")
    cols = [c[0] for c in cur.description]
    res = [dict(zip(cols, row)) for row in cur.fetchall()]
    conn.close()
    return jsonify(res), 200

# 7. GET SERVICES FOR A SPECIFIC DOCTOR
@bp.route('/doctors/<int:doctor_id>/services', methods=['GET'])
def list_doctor_services(doctor_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT s.ServiceID, s.ServiceName 
        FROM Services s
        JOIN DoctorServices ds ON s.ServiceID = ds.ServiceID
        WHERE ds.DoctorID = ?
    """, (doctor_id,))
    cols = [c[0] for c in cur.description]
    res = [dict(zip(cols, row)) for row in cur.fetchall()]
    conn.close()
    return jsonify(res), 200