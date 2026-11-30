const API_BASE = 'http://127.0.0.1:5000/api';

document.addEventListener('DOMContentLoaded', () => {
    // 1. Set the default date to NOW (local time)
    const now = new Date();
    const tzOffset = now.getTimezoneOffset() * 60000; // offset in milliseconds
    const localISOTime = (new Date(now - tzOffset)).toISOString().slice(0, 16);
    document.getElementById('appointment-date').value = localISOTime;

    fetchAppointments();
    populateDoctors();

    document.getElementById('refresh-btn').addEventListener('click', fetchAppointments);
    document.getElementById('booking-form').addEventListener('submit', handleBooking);
    document.getElementById('doctor-select').addEventListener('change', handleDoctorChange);
});

async function fetchAppointments() {
    try {
        const response = await fetch(`${API_BASE}/appointments/`);
        const appointments = await response.json();
        
        // 2. Get today at midnight (00:00:00) to filter out past appointments
        const today = new Date();
        today.setHours(0, 0, 0, 0);

        // 3. Filter to only show today and future, then sort chronologically
        const upcoming = appointments
            .filter(appt => new Date(appt.AppointmentDate) >= today)
            .sort((a, b) => new Date(a.AppointmentDate) - new Date(b.AppointmentDate));
        
        const tbody = document.getElementById('appointments-body');
        tbody.innerHTML = '';

        if (upcoming.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding: 2rem;">No upcoming appointments found.</td></tr>';
            return;
        }

        // Show the next 50
        upcoming.slice(0, 50).forEach(appt => {
            // 4. Safe date parsing (bypasses timezone shifts)
            const dateParts = appt.AppointmentDate.split('T');
            const dateStr = dateParts[0];
            const timeStr = dateParts[1].substring(0, 5); 
            
            const d = new Date(dateStr);
            const displayStr = d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' }) + ' at ' + timeStr;
            
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${displayStr}</td>
                <td>${appt.PatientName}</td>
                <td>${appt.DoctorName}</td>
                <td>${appt.ServiceName}</td>
                <td class="status-${appt.Status}">${appt.Status}</td>
                <td>
                    ${appt.Status === 'Scheduled' ? `
                        <button class="action-btn btn-cancel" onclick="cancelAppointment(${appt.AppointmentID})">Cancel</button>
                        <button class="action-btn btn-reschedule" onclick="rescheduleAppointment(${appt.AppointmentID})">Reschedule</button>
                    ` : '-'}
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (error) {
        console.error("Error fetching appointments:", error);
    }
}

async function populateDoctors() {
    try {
        const docRes = await fetch(`${API_BASE}/appointments/doctors`);
        const doctors = await docRes.json();
        const docSelect = document.getElementById('doctor-select');
        
        doctors.forEach(d => {
            docSelect.innerHTML += `<option value="${d.DoctorID}">Dr. ${d.FirstName} ${d.LastName}</option>`;
        });
    } catch (error) {
        console.error("Error loading doctors:", error);
    }
}

async function handleDoctorChange(e) {
    const doctorId = e.target.value;
    const svcSelect = document.getElementById('service-select');
    
    svcSelect.innerHTML = '<option value="">-- Choose a Service --</option>';
    if (!doctorId) return;

    try {
        const svcRes = await fetch(`${API_BASE}/appointments/doctors/${doctorId}/services`);
        const services = await svcRes.json();
        
        services.forEach(s => {
            svcSelect.innerHTML += `<option value="${s.ServiceID}">${s.ServiceName}</option>`;
        });
    } catch (error) {
        console.error("Error loading services:", error);
    }
}

async function handleBooking(e) {
    e.preventDefault();
    const msgDiv = document.getElementById('form-message');
    msgDiv.className = 'message';
    msgDiv.style.display = 'none';

    const payload = {
        patient_id: parseInt(document.getElementById('patient-id').value),
        doctor_id: parseInt(document.getElementById('doctor-select').value),
        service_id: parseInt(document.getElementById('service-select').value),
        appointment_date: document.getElementById('appointment-date').value
    };

    try {
        const response = await fetch(`${API_BASE}/appointments/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (response.ok) {
            msgDiv.textContent = `Success! Appointment ID ${data.appointment_id} booked.`;
            msgDiv.className = 'message success';
            document.getElementById('booking-form').reset();
            
            // Set the date back to now after form reset
            const now = new Date();
            const tzOffset = now.getTimezoneOffset() * 60000;
            document.getElementById('appointment-date').value = (new Date(now - tzOffset)).toISOString().slice(0, 16);

            await fetchAppointments(); 
            document.querySelector('.reception-panel').scrollIntoView({ behavior: 'smooth' });
        } else {
            msgDiv.textContent = data.errors ? data.errors.join(', ') : data.error;
            msgDiv.className = 'message error';
        }
    } catch (error) {
        msgDiv.textContent = "Network error. Is the Flask server running?";
        msgDiv.className = 'message error';
    }
}

async function cancelAppointment(id) {
    if (!confirm("Are you sure you want to cancel this appointment?")) return;
    try {
        const response = await fetch(`${API_BASE}/appointments/${id}/cancel`, { method: 'PATCH' });
        if (response.ok) fetchAppointments();
        else alert("Failed to cancel.");
    } catch (error) {
        console.error("Error cancelling:", error);
    }
}

async function rescheduleAppointment(id) {
    const newDate = prompt("Enter new date and time (YYYY-MM-DDTHH:MM):");
    if (!newDate) return;
    try {
        const response = await fetch(`${API_BASE}/appointments/${id}/reschedule`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ appointment_date: newDate })
        });
        const data = await response.json();
        if (response.ok) {
            fetchAppointments();
        } else {
            alert(data.errors ? data.errors.join(', ') : data.error);
        }
    } catch (error) {
        console.error("Error rescheduling:", error);
        alert("Network error. Is the Flask server running?");
    }
}