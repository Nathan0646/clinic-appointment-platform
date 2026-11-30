-- ============================================================
-- Clinic Appointment & Analytics Platform — Schema
-- ============================================================

USE ClinicDB
GO

CREATE TABLE Patients (
    PatientID     INT IDENTITY(1,1) PRIMARY KEY,
    FirstName     NVARCHAR(50)  NOT NULL,
    LastName      NVARCHAR(50)  NOT NULL,
    DateOfBirth   DATE          NOT NULL,
    Gender        NVARCHAR(10)  NULL,
    Phone         NVARCHAR(20)  NOT NULL,
    Email         NVARCHAR(100) NULL,
    CreatedAt     DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);

CREATE TABLE Doctors (
    DoctorID      INT IDENTITY(1,1) PRIMARY KEY,
    FirstName     NVARCHAR(50)  NOT NULL,
    LastName      NVARCHAR(50)  NOT NULL,
    Specialisation NVARCHAR(80) NOT NULL,
    Email         NVARCHAR(100) NULL
);

CREATE TABLE Services (
    ServiceID       INT IDENTITY(1,1) PRIMARY KEY,
    ServiceName     NVARCHAR(100) NOT NULL,
    DurationMinutes INT           NOT NULL CHECK (DurationMinutes > 0),
    Price           DECIMAL(10,2) NOT NULL CHECK (Price >= 0)
);

-- Which doctor can perform which service (many-to-many)
CREATE TABLE DoctorServices (
    DoctorID   INT NOT NULL,
    ServiceID  INT NOT NULL,
    PRIMARY KEY (DoctorID, ServiceID),
    FOREIGN KEY (DoctorID)  REFERENCES Doctors(DoctorID),
    FOREIGN KEY (ServiceID) REFERENCES Services(ServiceID)
);

CREATE TABLE Appointments (
    AppointmentID    INT IDENTITY(1,1) PRIMARY KEY,
    PatientID        INT          NOT NULL,
    DoctorID         INT          NOT NULL,
    ServiceID        INT          NOT NULL,
    AppointmentDate  DATETIME2    NOT NULL,
    Status           VARCHAR(10)  NOT NULL
                     CHECK (Status IN ('Scheduled','Completed','Cancelled','NoShow')),
    PriceAtBooking   DECIMAL(10,2) NOT NULL,
    Notes            NVARCHAR(255) NULL,
    CreatedAt        DATETIME2    NOT NULL DEFAULT SYSUTCDATETIME(),
    FOREIGN KEY (PatientID) REFERENCES Patients(PatientID),
    FOREIGN KEY (DoctorID)  REFERENCES Doctors(DoctorID),
    FOREIGN KEY (ServiceID) REFERENCES Services(ServiceID)
);

CREATE TABLE Payments (
    PaymentID      INT IDENTITY(1,1) PRIMARY KEY,
    AppointmentID  INT           NOT NULL UNIQUE,   -- one payment per appointment
    Amount         DECIMAL(10,2) NOT NULL CHECK (Amount >= 0),
    PaymentDate    DATETIME2     NOT NULL,
    Method         VARCHAR(15)   NOT NULL
                   CHECK (Method IN ('Cash','Card','Insurance','Online')),
    FOREIGN KEY (AppointmentID) REFERENCES Appointments(AppointmentID)
);

-- Indexes that match how the API and Power BI will query
CREATE INDEX IX_Appointments_Date     ON Appointments(AppointmentDate);
CREATE INDEX IX_Appointments_Doctor   ON Appointments(DoctorID, AppointmentDate);
CREATE INDEX IX_Appointments_Patient  ON Appointments(PatientID, AppointmentDate);
CREATE INDEX IX_Appointments_Status   ON Appointments(Status);

GO
CREATE VIEW vw_AppointmentAnalytics AS
SELECT 
    a.AppointmentID,
    a.AppointmentDate,
    CAST(a.AppointmentDate AS DATE) AS AppointmentDateOnly, -- Strips the time
    a.Status,
    a.PriceAtBooking,
    p.FirstName + ' ' + p.LastName AS PatientName,
    d.FirstName + ' ' + d.LastName AS DoctorName,
    d.Specialisation,
    s.ServiceName,
    COALESCE(pay.Amount, 0) AS AmountPaid  -- 0 if no payment exists
FROM Appointments a
JOIN Patients p ON a.PatientID = p.PatientID
JOIN Doctors d ON a.DoctorID = d.DoctorID
JOIN Services s ON a.ServiceID = s.ServiceID
LEFT JOIN Payments pay ON a.AppointmentID = pay.AppointmentID;

-- Sanity Checks
SELECT COUNT(*) FROM Appointments; -- Should be around 3000
SELECT Status, COUNT(*) FROM Appointments GROUP BY Status; -- Should be mostly Completed/Scheduled
SELECT TOP 10 * FROM Appointments ORDER BY AppointmentDate DESC;

SELECT TOP 5 DoctorID, ServiceID 
FROM DoctorServices;

SELECT TOP 1 PatientID FROM Patients;

SELECT TOP 10 AppointmentID, AppointmentDate, Status 
FROM Appointments 
ORDER BY AppointmentID DESC;