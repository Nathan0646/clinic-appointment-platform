# seed_data.py
import random
from app.db import get_db_connection
from datetime import datetime, timedelta
from faker import Faker

fake = Faker("en_GB")

CONN = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=NL\\SQLEXPRESS;" 
    "DATABASE=ClinicDB;"
    "Trusted_Connection=yes;TrustServerCertificate=yes;"
)

SPECIALISATIONS = {
    "General Practice": ["Consultation", "Health Check"],
    "Dermatology":      ["Skin Consultation", "Mole Check"],
    "Physiotherapy":    ["Physio Session", "Sports Injury Assessment"],
    "Cardiology":       ["Cardiac Review", "ECG"],
}

SERVICES = [
    # (name, duration, price)
    ("Consultation", 20, 60.00),
    ("Health Check", 40, 120.00),
    ("Skin Consultation", 20, 90.00),
    ("Mole Check", 15, 75.00),
    ("Physio Session", 45, 70.00),
    ("Sports Injury Assessment", 30, 85.00),
    ("Cardiac Review", 30, 150.00),
    ("ECG", 20, 110.00),
]

def hour_weight(h: int) -> float:
    # Morning-heavy, lunch dip, afternoon bump
    return {9:1.3,10:1.5,11:1.4,12:0.6,13:1.0,14:1.2,15:1.3,16:1.0,17:0.5}.get(h, 0.0)

def main():
    conn = get_db_connection()
    cur = conn.cursor()
    random.seed(42)  # reproducible

    # Clean up any partial data if the script crashed previously
    cur.execute("DELETE FROM Payments")
    cur.execute("DELETE FROM Appointments")
    cur.execute("DELETE FROM DoctorServices")
    cur.execute("DELETE FROM Doctors")
    cur.execute("DELETE FROM Patients")
    cur.execute("DELETE FROM Services")
    conn.commit()

    # --- Services ---
    cur.executemany(
        "INSERT INTO Services (ServiceName, DurationMinutes, Price) VALUES (?,?,?)",
        SERVICES
    )
    conn.commit()
    cur.execute("SELECT ServiceID, ServiceName FROM Services")
    service_ids = {name: sid for sid, name in cur.fetchall()}

    # --- Doctors (2 per specialisation) ---
    doctors = []
    for spec, _ in SPECIALISATIONS.items():
        for _ in range(2):
            doctors.append((fake.first_name(), fake.last_name(), spec))
    cur.executemany(
        "INSERT INTO Doctors (FirstName, LastName, Specialisation) VALUES (?,?,?)",
        doctors
    )
    conn.commit()
    cur.execute("SELECT DoctorID, Specialisation FROM Doctors")
    doctor_rows = cur.fetchall()

    # --- DoctorServices mapping ---
    ds_rows = []
    for doc_id, spec in doctor_rows:
        for svc_name in SPECIALISATIONS[spec]:
            ds_rows.append((doc_id, service_ids[svc_name]))
    cur.executemany(
        "INSERT INTO DoctorServices (DoctorID, ServiceID) VALUES (?,?)", ds_rows
    )
    conn.commit()

    # --- Patients ---
    patients = []
    for _ in range(800):
        dob = fake.date_of_birth(minimum_age=1, maximum_age=90)
        patients.append((
            fake.first_name(), fake.last_name(), dob,
            random.choice(["M","F","Other"]),
            fake.phone_number()[:20],
            fake.email() if random.random() < 0.8 else None,
        ))
    cur.executemany(
        "INSERT INTO Patients (FirstName,LastName,DateOfBirth,Gender,Phone,Email) "
        "VALUES (?,?,?,?,?,?)", patients
    )
    conn.commit()
    cur.execute("SELECT PatientID FROM Patients")
    patient_ids = [r[0] for r in cur.fetchall()]

    # --- Appointments (past 6 months + next 3 months) ---
    today = datetime.now()
    start = today - timedelta(days=180)
    end   = today + timedelta(days=90)
    total_days = (end - start).days

    appointments = []
    for _ in range(3000):
        # Pick a day of the week (0=Mon, 6=Sun). Weights: Sun=0 so it's never picked.
        weekday = random.choices(
            [0, 1, 2, 3, 4, 5, 6], 
            weights=[1.4, 1.3, 1.1, 1.0, 0.8, 0.6, 0.0], 
            k=1
        )[0]
        
        # Pick a random day between start and end
        d = start + timedelta(days=random.randint(0, total_days))
        # Roll forward to the chosen weekday
        days_ahead = weekday - d.weekday()
        if days_ahead < 0:  # Target day is next week
            days_ahead += 7
        d = d + timedelta(days=days_ahead)

        hours = [9,10,11,12,13,14,15,16,17]
        h = random.choices(hours, weights=[hour_weight(x) for x in hours], k=1)[0]
        m = random.choice([0,15,30,45])
        appt_dt = d.replace(hour=h, minute=m, second=0, microsecond=0)

        doc_id, _spec = random.choice(doctor_rows)
        svc_id = random.choice(
            [sid for (did, sid) in ds_rows if did == doc_id]
        )
        cur.execute("SELECT Price FROM Services WHERE ServiceID=?", svc_id)
        price = cur.fetchone()[0]

        if appt_dt < today:
            r = random.random()
            status = "Completed" if r < 0.80 else ("Cancelled" if r < 0.92 else "NoShow")
        else:
            status = "Scheduled"

        appointments.append((
            random.choice(patient_ids), doc_id, svc_id,
            appt_dt, status, price,
        ))

    cur.executemany(
        "INSERT INTO Appointments "
        "(PatientID,DoctorID,ServiceID,AppointmentDate,Status,PriceAtBooking) "
        "VALUES (?,?,?,?,?,?)", appointments
    )
    conn.commit()

    # --- Payments only for Completed appointments ---
    cur.execute(
        "SELECT AppointmentID, PriceAtBooking, AppointmentDate "
        "FROM Appointments WHERE Status='Completed'"
    )
    completed = cur.fetchall()
    payments = []
    for appt_id, price, appt_dt in completed:
        method = random.choices(
            ["Card","Cash","Insurance","Online"],
            weights=[5,2,2,1], k=1
        )[0]
        pay_dt = appt_dt + timedelta(minutes=random.randint(0, 30))
        payments.append((appt_id, price, pay_dt, method))

    cur.executemany(
        "INSERT INTO Payments (AppointmentID,Amount,PaymentDate,Method) "
        "VALUES (?,?,?,?)", payments
    )
    conn.commit()

    print(f"Seeded: {len(patient_ids)} patients, {len(doctor_rows)} doctors, "
          f"{len(appointments)} appointments, {len(payments)} payments")
    conn.close()

if __name__ == "__main__":
    main()