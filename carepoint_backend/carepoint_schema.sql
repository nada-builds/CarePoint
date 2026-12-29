-- CarePoint schema (SQLite), generated from CarePoint_v3_Class model.
-- Run: sqlite3 carepoint.db < carepoint_schema.sql   (back up carepoint.db first)
-- Enable on EVERY connection in db.py:  PRAGMA foreign_keys = ON;
PRAGMA foreign_keys = ON;

-- ---------- Users (User <- StaffUser, Patient) ----------
CREATE TABLE users (
  id            TEXT PRIMARY KEY,
  name          TEXT NOT NULL,
  phone         TEXT,
  password_hash TEXT              -- not in the diagram; needed for hashed per-user passwords
);

CREATE TABLE staff_users (
  user_id        TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  email          TEXT NOT NULL UNIQUE,
  role           TEXT NOT NULL CHECK (role IN (
                   'ADMIN','RECEPTIONIST','OBGYN','ONCOLOGIST','CARDIOLOGIST',
                   'PEDIATRICIAN','NURSE','MIDWIFE','SONOGRAPHER','ACCOUNTANT',
                   'KITCHEN_STAFF','HOUSEKEEPER')),
  status         TEXT NOT NULL DEFAULT 'active',
  session_active INTEGER NOT NULL DEFAULT 0 CHECK (session_active IN (0,1))
);

CREATE TABLE patients (
  user_id           TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  dob               TEXT,
  blood_type        TEXT,
  care_status       TEXT,
  allergies         TEXT,
  emergency_contact TEXT,
  mother_id         TEXT REFERENCES patients(user_id) ON DELETE SET NULL  -- mother/children
);

-- ---------- Clinical ----------
CREATE TABLE appointments (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id TEXT NOT NULL REFERENCES patients(user_id) ON DELETE CASCADE,
  doctor_id  TEXT NOT NULL REFERENCES staff_users(user_id),
  date       TEXT NOT NULL,
  time       TEXT,
  dept       TEXT,
  status     TEXT NOT NULL DEFAULT 'SCHEDULED'
             CHECK (status IN ('SCHEDULED','COMPLETED','CANCELLED')),
  note       TEXT
);

CREATE TABLE medical_records (
  id         TEXT PRIMARY KEY,
  patient_id TEXT NOT NULL REFERENCES patients(user_id) ON DELETE CASCADE,
  date       TEXT,
  type       TEXT,
  title      TEXT,
  notes      TEXT,
  plan       TEXT
);

CREATE TABLE growth_measurements (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id TEXT NOT NULL REFERENCES patients(user_id) ON DELETE CASCADE,
  date       TEXT NOT NULL,
  weight_kg  REAL,
  length_cm  REAL,
  head_cm    REAL
);

CREATE TABLE vaccinations (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id TEXT NOT NULL REFERENCES patients(user_id) ON DELETE CASCADE,
  vaccine    TEXT NOT NULL,
  date       TEXT
);

CREATE TABLE symptoms (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id TEXT NOT NULL REFERENCES patients(user_id) ON DELETE CASCADE,
  date       TEXT,
  text       TEXT NOT NULL,
  severity   TEXT
);

CREATE TABLE lab_tests (
  id         TEXT PRIMARY KEY,
  patient_id TEXT NOT NULL REFERENCES patients(user_id) ON DELETE CASCADE,
  ordered_by TEXT NOT NULL REFERENCES staff_users(user_id),
  test       TEXT NOT NULL,
  date       TEXT,
  status     TEXT NOT NULL DEFAULT 'REQUESTED'
             CHECK (status IN ('REQUESTED','ACCEPTED','DECLINED','DONE')),
  result     TEXT,
  reviewed   INTEGER NOT NULL DEFAULT 0 CHECK (reviewed IN (0,1))
);

-- ---------- Beds, nutrition, billing ----------
CREATE TABLE beds (
  id            TEXT PRIMARY KEY,
  ward          TEXT,
  room          TEXT,
  status        TEXT NOT NULL DEFAULT 'AVAILABLE'
                CHECK (status IN ('AVAILABLE','OCCUPIED','NEEDS_CLEANING')),
  admitted_date TEXT,
  patient_id    TEXT UNIQUE REFERENCES patients(user_id) ON DELETE SET NULL  -- 0..1 : 0..1
);

CREATE TABLE meal_plans (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id TEXT NOT NULL REFERENCES patients(user_id) ON DELETE CASCADE,
  plan       TEXT NOT NULL,
  ward       TEXT,
  status     TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','DELIVERED'))
);

CREATE TABLE invoices (
  id          TEXT PRIMARY KEY,
  patient_id  TEXT NOT NULL REFERENCES patients(user_id),
  date        TEXT,
  desc        TEXT,
  amount      REAL NOT NULL CHECK (amount >= 0),
  amount_paid REAL NOT NULL DEFAULT 0 CHECK (amount_paid >= 0),
  status      TEXT NOT NULL DEFAULT 'PENDING'
              CHECK (status IN ('PENDING','PARTIALLY_PAID','PAID','REFUNDED','INSURANCE'))
);

-- ---------- Inventory ----------
CREATE TABLE inventory_items (
  id        TEXT PRIMARY KEY,
  name      TEXT NOT NULL,
  category  TEXT,
  qty       INTEGER NOT NULL DEFAULT 0,
  threshold INTEGER NOT NULL DEFAULT 0,
  expiry    TEXT
);

CREATE TABLE purchase_orders (
  id      TEXT PRIMARY KEY,
  item_id TEXT NOT NULL REFERENCES inventory_items(id),
  qty     INTEGER NOT NULL CHECK (qty > 0),
  date    TEXT,
  status  TEXT NOT NULL DEFAULT 'ORDERED' CHECK (status IN ('ORDERED','RECEIVED','CANCELLED'))
);

CREATE TABLE kitchen_stock_items (
  id   TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  unit TEXT,
  qty  INTEGER NOT NULL DEFAULT 0,
  min  INTEGER,
  max  INTEGER
);

-- ---------- Staff admin ----------
CREATE TABLE attendance_records (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  staff_id  TEXT NOT NULL REFERENCES staff_users(user_id) ON DELETE CASCADE,
  date      TEXT NOT NULL,
  clock_in  TEXT,
  clock_out TEXT,
  hours     REAL
);

CREATE TABLE roster_shifts (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  staff_id TEXT NOT NULL REFERENCES staff_users(user_id) ON DELETE CASCADE,
  day      TEXT NOT NULL,
  shift    TEXT NOT NULL
);

-- ---------- Quality & audit ----------
CREATE TABLE quality_audits (
  id     TEXT PRIMARY KEY,
  date   TEXT,
  dept   TEXT,
  result TEXT,
  note   TEXT
);

CREATE TABLE corrective_actions (
  id       TEXT PRIMARY KEY,
  audit_id TEXT NOT NULL REFERENCES quality_audits(id) ON DELETE CASCADE,
  dept     TEXT,
  text     TEXT NOT NULL,
  due      TEXT,
  status   TEXT
);

CREATE TABLE audit_log (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  time    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
  action  TEXT NOT NULL,
  details TEXT
);

-- ---------- Indexes on foreign keys ----------
CREATE INDEX idx_appt_patient  ON appointments(patient_id);
CREATE INDEX idx_appt_doctor   ON appointments(doctor_id, date);
CREATE INDEX idx_rec_patient   ON medical_records(patient_id);
CREATE INDEX idx_lab_patient   ON lab_tests(patient_id);
CREATE INDEX idx_inv_patient   ON invoices(patient_id);
CREATE INDEX idx_audit_user    ON audit_log(user_id);
CREATE INDEX idx_po_item       ON purchase_orders(item_id);
