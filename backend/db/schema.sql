CREATE TABLE patients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100),
    phone VARCHAR(20) UNIQUE,
    preferred_language VARCHAR(10) DEFAULT 'en',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE doctors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100),
    specialty VARCHAR(100)
);

CREATE TABLE doctor_schedule (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doctor_id UUID REFERENCES doctors(id),
    date DATE,
    available_slots JSONB  -- ["10:00", "14:00", "16:30"]
);

CREATE TABLE appointments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID REFERENCES patients(id),
    doctor_id UUID REFERENCES doctors(id),
    date DATE,
    time VARCHAR(10),
    status VARCHAR(20) DEFAULT 'confirmed',  -- confirmed/cancelled/rescheduled
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE interaction_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID REFERENCES patients(id),
    session_id VARCHAR(100),
    summary TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO doctors (name, specialty) VALUES
  ('Dr. Sharma', 'cardiologist'),
  ('Dr. Priya', 'dermatologist'),
  ('Dr. Kumar', 'general physician');

INSERT INTO doctor_schedule (doctor_id, date, available_slots)
VALUES 
  ('<dr_sharma_id>', '2026-04-23', '["10:00","14:00","16:30"]');