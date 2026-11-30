# Clinic Appointment & Analytics Platform

A full-stack data platform designed for a healthcare clinic. This project handles patient bookings, staff scheduling, and provides a business intelligence dashboard for management.

## Project Overview
This system consists of three main components:
1. **Relational Database (SQL Server):** A normalized schema with foreign keys, indexes, and a Python seed script to generate realistic fake data (3,000+ appointments).
2. **REST API (Python/Flask):** A backend that handles booking, canceling, and rescheduling appointments, with server-side validation (e.g., preventing double bookings).
3. **Web App & Analytics (JS / Power BI):** A receptionist booking interface and an interactive Power BI dashboard connected directly to the SQL Server.

## Screenshots

### Web App (Reception & Booking)
![Web App](web_app_screenshot.png)

### Power BI Dashboard
![Dashboard](dashboard_screenshot.png)

## Tech Stack
- **Database:** Microsoft SQL Server (T-SQL)
- **Backend:** Python 3, Flask, pyodbc
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Business Intelligence:** Power BI Desktop
- **Data Generation:** Faker (Python)
- **Authentication:** Connects to SQL Server using Windows Authentication (`Trusted_Connection=yes`).

## Repository Structure
- `/app` - Flask backend (routes, validators, database connection)
- `/frontend` - Vanilla JS Reception & Booking UI
- `seed_data.py` - Python script to generate realistic appointments
- `run.py` - Entry point for the Flask API

## How to Run Locally

Follow these steps in order to set up the database, generate data, and run the full stack.

**1. Database Setup**
1. Open SQL Server Management Studio (SSMS) or VS Code.
2. Create a new database named `ClinicDB`.
3. Run `ClinicDB_Tables.sql` to create the tables and the `vw_AppointmentAnalytics` view.

**2. Environment & Data**
Open a terminal in the project root and run:
```bash
# Create and activate virtual environment (Windows)
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Update the .env file with your SQL Server instance name, then seed the database
python seed_data.py
```
**3. Start the Backend**

```bash
# Start the Flask server (keep this terminal running)
python run.py
```
**4. Start the Frontend**

1. Open the `frontend/index.html` file in VS Code.
2. Right-click and select **"Open with Live Server"** (ensure the extension is installed).
3. The app will open in your browser. *(The Flask API must be running in the background on port 5000).*

## Engineering Decisions

- **Data Integrity:** Doctor/Service pairings are enforced via a junction table (`DoctorServices`) at the database level, preventing invalid bookings from ever reaching the API.
- **Price Snapshotting:** Appointment records store `PriceAtBooking` so that historical revenue reports are not altered if service prices change in the future.
- **Server-side Validation:** The Flask API validates double-bookings and date formats before executing SQL queries, returning clean `422 Unprocessable Entity` errors.
- **Timezone Handling:** The backend explicitly serializes `DATETIME2` values to strings without timezone offsets, ensuring the frontend displays exactly what is in the database.
- **Frontend State Management:** The frontend uses vanilla JavaScript to handle dynamic API calls, filter out historical data, and parse `DATETIME` strings securely to avoid browser timezone shifting.
