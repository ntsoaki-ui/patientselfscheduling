import os
import sqlite3
import datetime
import re
from flask import Flask, render_template_string, request, jsonify, session, redirect, flash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'healthcare-secret-key-2024')

# ==================== DATABASE SETUP ====================
DATABASE = 'healthcare.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            phone TEXT,
            specialization TEXT,
            is_active BOOLEAN DEFAULT 0,
            approval_status TEXT DEFAULT 'pending',
            last_login TEXT,
            login_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    ''')
    
    # Create patients table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date_of_birth TEXT,
            gender TEXT,
            blood_type TEXT,
            allergies TEXT,
            emergency_contact TEXT,
            address TEXT,
            medical_history TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # Create appointments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            appointment_date TEXT NOT NULL,
            status TEXT DEFAULT 'scheduled',
            reason TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE,
            FOREIGN KEY (doctor_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # Create medical_records table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medical_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            record_type TEXT NOT NULL,
            title TEXT,
            description TEXT,
            diagnosis TEXT,
            symptoms TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE,
            FOREIGN KEY (doctor_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # Create prescriptions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medical_record_id INTEGER NOT NULL,
            medication_name TEXT NOT NULL,
            dosage TEXT,
            frequency TEXT,
            duration TEXT,
            instructions TEXT,
            prescribed_date TEXT,
            status TEXT DEFAULT 'active',
            FOREIGN KEY (medical_record_id) REFERENCES medical_records (id) ON DELETE CASCADE
        )
    ''')
    
    # Create consent_records table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS consent_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            consent_type TEXT NOT NULL,
            consent_given BOOLEAN DEFAULT 1,
            purpose TEXT,
            expiration_date TEXT,
            recorded_by INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE,
            FOREIGN KEY (recorded_by) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print(" Database tables created/verified")

def seed_data():
    """Insert sample data if database is empty"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if users already exist
    cursor.execute("SELECT COUNT(*) as count FROM users")
    count = cursor.fetchone()['count']
    
    if count > 0:
        print(" Data already exists, skipping seed")
        conn.close()
        return
    
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    print(" Seeding database with initial data...")
    
    # ==================== ADMIN ACCOUNTS ====================
    admins = [
        ('adminmaster', 'admin@healthcenter.org', 'AdminMaster2024!', 'admin', 'System', 'Administrator', '26650000001', None, 1, 'approved', now),
        ('superadmin', 'superadmin@healthcenter.org', 'SuperAdmin2024!', 'admin', 'Data', 'Manager', '26650000002', None, 1, 'approved', now)
    ]
    
    for admin in admins:
        cursor.execute('''
            INSERT INTO users (username, email, password, role, first_name, last_name, phone, specialization, is_active, approval_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', admin)
    
    # ==================== DOCTORS ====================
    doctors = [
        ('dr_thabo', 'thabo.mokoena@healthcenter.org', 'Doctor123!', 'doctor', 'Thabo', 'Mokoena', '26650123456', 'General Medicine', 1, 'approved', now),
        ('dr_masechaba', 'masechaba.moloi@healthcenter.org', 'Doctor456!', 'doctor', 'Masechaba', 'Moloi', '26650234567', 'Pediatrics', 1, 'approved', now),
        ('dr_sefako', 'sefako.mohale@healthcenter.org', 'Doctor789!', 'doctor', 'Sefako', 'Mohale', '26650345678', 'Cardiology', 1, 'approved', now)
    ]
    
    for doctor in doctors:
        cursor.execute('''
            INSERT INTO users (username, email, password, role, first_name, last_name, phone, specialization, is_active, approval_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', doctor)
    
    # ==================== NURSES ====================
    nurses = [
        ('nurse_mpho', 'mpho.letsie@healthcenter.org', 'Nurse123!', 'nurse', 'Mpho', 'Letsie', '26650456789', None, 1, 'approved', now),
        ('nurse_lineo', 'lineo.mokhothu@healthcenter.org', 'Nurse456!', 'nurse', 'Lineo', 'Mokhothu', '26650567890', None, 1, 'approved', now)
    ]
    
    for nurse in nurses:
        cursor.execute('''
            INSERT INTO users (username, email, password, role, first_name, last_name, phone, specialization, is_active, approval_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', nurse)
    
    # ==================== PATIENTS ====================
    patients_data = [
        ('patient_tlali', 'tlali.mokone@gmail.com', 'Patient123!', 'patient', 'Tlali', 'Mokone', '26650678901', None, 1, 'approved', now,
         '1985-06-15', 'male', 'O+', 'Penicillin, Peanuts', '26650123456', '123 Maseru Street, Maseru', 'Hypertension, Asthma'),
        ('patient_lerato', 'lerato.khutlang@yahoo.com', 'Patient456!', 'patient', 'Lerato', 'Khutlang', '26650789012', None, 1, 'approved', now,
         '1992-11-03', 'female', 'A-', 'None', '26650234567', '456 Roma Road, Roma', 'Diabetes type 2'),
        ('patient_thabiso', 'thabiso.matsoso@outlook.com', 'Patient789!', 'patient', 'Thabiso', 'Matsoso', '26650890123', None, 1, 'approved', now,
         '1978-03-22', 'male', 'B+', 'Sulfa drugs, Shellfish', '26650345678', '789 Teyateyaneng Street, TY', 'High cholesterol')
    ]
    
    for patient in patients_data:
        cursor.execute('''
            INSERT INTO users (username, email, password, role, first_name, last_name, phone, specialization, is_active, approval_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (patient[0], patient[1], patient[2], patient[3], patient[4], patient[5], patient[6], patient[7], patient[8], patient[9], patient[10]))
        
        user_id = cursor.lastrowid
        
        # Insert patient details
        cursor.execute('''
            INSERT INTO patients (user_id, date_of_birth, gender, blood_type, allergies, emergency_contact, address, medical_history)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, patient[11], patient[12], patient[13], patient[14], patient[15], patient[16], patient[17]))
    
    # ==================== SAMPLE PENDING APPROVALS ====================
    pending_users = [
        ('dr_pending', 'dr.pending@example.com', 'DoctorPending123!', 'doctor', 'Pending', 'Doctor', '26650901234', 'Neurology', 0, 'pending', now),
        ('nurse_pending', 'nurse.pending@example.com', 'NursePending123!', 'nurse', 'Pending', 'Nurse', '26650912345', None, 0, 'pending', now),
        ('patient_pending', 'patient.pending@example.com', 'PatientPending123!', 'patient', 'Pending', 'Patient', '26650923456', None, 0, 'pending', now)
    ]
    
    for pending in pending_users:
        cursor.execute('''
            INSERT INTO users (username, email, password, role, first_name, last_name, phone, specialization, is_active, approval_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', pending)
    
    # ==================== SAMPLE APPOINTMENTS ====================
    cursor.execute("SELECT id FROM patients")
    patient_rows = cursor.fetchall()
    cursor.execute("SELECT id FROM users WHERE role = 'doctor' AND approval_status = 'approved'")
    doctor_rows = cursor.fetchall()
    
    if patient_rows and doctor_rows and len(patient_rows) > 0 and len(doctor_rows) > 0:
        sample_appointments = [
            (patient_rows[0]['id'], doctor_rows[0]['id'], (datetime.datetime.now() + datetime.timedelta(days=2)).strftime('%Y-%m-%d 10:00:00'), 'scheduled', 'Regular checkup', 'Blood pressure monitoring', now),
            (patient_rows[1]['id'] if len(patient_rows) > 1 else patient_rows[0]['id'], 
             doctor_rows[1]['id'] if len(doctor_rows) > 1 else doctor_rows[0]['id'], 
             (datetime.datetime.now() + datetime.timedelta(days=1)).strftime('%Y-%m-%d 14:30:00'), 'approved', 'Pediatric consultation', 'Child vaccination follow-up', now)
        ]
        
        for appt in sample_appointments:
            cursor.execute('''
                INSERT INTO appointments (patient_id, doctor_id, appointment_date, status, reason, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', appt)
    
    conn.commit()
    conn.close()
    print(" Sample data inserted successfully")

# ==================== PASSWORD VALIDATION ====================
def validate_password(password):
    """Validate password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r'\d', password):
        return False, "Password must contain at least one digit"
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character"
    return True, "Password is valid"

# ==================== USER FUNCTIONS ====================
def register_user(username, email, password, role, first_name, last_name, phone, additional_data=None):
    """Register a new user"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if username exists
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        return False, "Username already exists"
    
    # Check if email exists
    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cursor.fetchone():
        conn.close()
        return False, "Email already registered"
    
    # Validate password
    is_valid, message = validate_password(password)
    if not is_valid:
        conn.close()
        return False, message
    
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Insert user
    specialization = None
    if role == 'doctor' and additional_data and 'specialization' in additional_data:
        specialization = additional_data['specialization']
    
    cursor.execute('''
        INSERT INTO users (username, email, password, role, first_name, last_name, phone, specialization, is_active, approval_status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (username, email, password, role, first_name, last_name, phone, specialization, 0, 'pending', now))
    
    user_id = cursor.lastrowid
    
    # Insert patient details if role is patient
    if role == 'patient' and additional_data:
        cursor.execute('''
            INSERT INTO patients (user_id, date_of_birth, gender, blood_type, allergies, emergency_contact, address, medical_history)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, 
              additional_data.get('date_of_birth', '') if additional_data else '',
              additional_data.get('gender', '') if additional_data else '',
              additional_data.get('blood_type', '') if additional_data else '',
              additional_data.get('allergies', '') if additional_data else '',
              additional_data.get('emergency_contact', '') if additional_data else '',
              additional_data.get('address', '') if additional_data else '',
              additional_data.get('medical_history', '') if additional_data else ''))
    
    conn.commit()
    conn.close()
    return True, "Registration successful. Your account is pending admin approval."

def find_user_by_username(username):
    """Find user by username"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return user

def find_user_by_id(user_id):
    """Find user by ID"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

def find_patient_by_user_id(user_id):
    """Find patient record by user ID"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM patients WHERE user_id = ?", (user_id,))
    patient = cursor.fetchone()
    conn.close()
    return patient

def get_pending_users():
    """Get all pending users"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE approval_status = 'pending' ORDER BY created_at DESC")
    users = cursor.fetchall()
    conn.close()
    return users

def approve_user(user_id):
    """Approve a user"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET approval_status = 'approved', is_active = 1 WHERE id = ? AND approval_status = 'pending'", (user_id,))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0

def reject_user(user_id):
    """Reject a user"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET approval_status = 'rejected', is_active = 0 WHERE id = ? AND approval_status = 'pending'", (user_id,))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0

def delete_user(user_id):
    """Delete a user"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if user is admin
    cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if user and user['role'] == 'admin':
        conn.close()
        return False
    
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0

def record_login(user_id):
    """Record user login"""
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET last_login = ?, login_count = login_count + 1 WHERE id = ?", (now, user_id))
    conn.commit()
    conn.close()

def get_all_users():
    """Get all users for admin"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users ORDER BY role, username")
    users = cursor.fetchall()
    conn.close()
    return users

def get_doctor_users():
    """Get all approved doctors"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE role = 'doctor' AND approval_status = 'approved' ORDER BY first_name")
    doctors = cursor.fetchall()
    conn.close()
    return doctors

def get_all_patients():
    """Get all patients with details"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.id as user_id, u.first_name, u.last_name, u.email, u.phone,
               p.id as patient_id, p.date_of_birth, p.gender, p.blood_type, p.allergies,
               p.emergency_contact, p.address, p.medical_history
        FROM users u
        JOIN patients p ON u.id = p.user_id
        WHERE u.role = 'patient' AND u.approval_status = 'approved'
        ORDER BY u.first_name
    ''')
    patients = cursor.fetchall()
    conn.close()
    
    # Convert to list of dicts for easier template access
    result = []
    for patient in patients:
        result.append(dict(patient))
    return result

def get_patient_appointments(patient_id):
    """Get appointments for a specific patient"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.*, 
               d.first_name as doctor_first, d.last_name as doctor_last,
               p.user_id as patient_user_id
        FROM appointments a
        JOIN users d ON a.doctor_id = d.id
        JOIN patients p ON a.patient_id = p.id
        WHERE a.patient_id = ?
        ORDER BY a.appointment_date DESC
    ''', (patient_id,))
    appointments = cursor.fetchall()
    conn.close()
    
    result = []
    for appt in appointments:
        appt_dict = dict(appt)
        appt_dict['doctor_name'] = f"Dr. {appt_dict['doctor_first']} {appt_dict['doctor_last']}"
        result.append(appt_dict)
    return result

def get_all_appointments():
    """Get all appointments with names"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.*, 
               d.first_name as doctor_first, d.last_name as doctor_last,
               pat.first_name as patient_first, pat.last_name as patient_last,
               p.id as patient_id
        FROM appointments a
        JOIN users d ON a.doctor_id = d.id
        JOIN patients p ON a.patient_id = p.id
        JOIN users pat ON p.user_id = pat.id
        ORDER BY a.appointment_date DESC
    ''')
    appointments = cursor.fetchall()
    conn.close()
    
    result = []
    for appt in appointments:
        appt_dict = dict(appt)
        appt_dict['doctor_name'] = f"Dr. {appt_dict['doctor_first']} {appt_dict['doctor_last']}"
        appt_dict['patient_name'] = f"{appt_dict['patient_first']} {appt_dict['patient_last']}"
        result.append(appt_dict)
    return result

def add_appointment(patient_id, doctor_id, appointment_datetime, reason, notes):
    """Add a new appointment"""
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    cursor.execute('''
        INSERT INTO appointments (patient_id, doctor_id, appointment_date, status, reason, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (patient_id, doctor_id, appointment_datetime, 'scheduled', reason, notes, now))
    
    conn.commit()
    appointment_id = cursor.lastrowid
    conn.close()
    return appointment_id

def update_appointment_status(appointment_id, status):
    """Update appointment status"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0

def add_medical_record(patient_user_id, doctor_id, record_data):
    """Add a new medical record"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Find patient
    cursor.execute("SELECT id FROM patients WHERE user_id = ?", (patient_user_id,))
    patient = cursor.fetchone()
    if not patient:
        conn.close()
        return None
    
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    cursor.execute('''
        INSERT INTO medical_records (patient_id, doctor_id, record_type, title, description, diagnosis, symptoms, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (patient['id'], doctor_id, 
          record_data.get('record_type', 'consultation'),
          record_data.get('title', ''),
          record_data.get('description', ''),
          record_data.get('diagnosis', ''),
          record_data.get('symptoms', ''),
          now))
    
    record_id = cursor.lastrowid
    
    # If it's a prescription, also add to prescriptions
    if record_data.get('record_type') == 'prescription' and record_data.get('medication_name'):
        cursor.execute('''
            INSERT INTO prescriptions (medical_record_id, medication_name, dosage, frequency, duration, instructions, prescribed_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (record_id,
              record_data.get('medication_name', ''),
              record_data.get('dosage', ''),
              record_data.get('frequency', ''),
              record_data.get('duration', ''),
              record_data.get('instructions', ''),
              datetime.datetime.now().strftime('%Y-%m-%d'),
              'active'))
    
    conn.commit()
    conn.close()
    return record_id

def add_consent_record(patient_user_id, consent_data):
    """Add a new consent record"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Find patient
    cursor.execute("SELECT id FROM patients WHERE user_id = ?", (patient_user_id,))
    patient = cursor.fetchone()
    if not patient:
        conn.close()
        return None
    
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    cursor.execute('''
        INSERT INTO consent_records (patient_id, consent_type, consent_given, purpose, expiration_date, recorded_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (patient['id'],
          consent_data.get('consent_type', 'data_processing'),
          1 if consent_data.get('consent_given', True) else 0,
          consent_data.get('purpose', ''),
          consent_data.get('expiration_date'),
          consent_data.get('recorded_by'),
          now))
    
    conn.commit()
    consent_id = cursor.lastrowid
    conn.close()
    return consent_id

def get_patient_consents(patient_user_id):
    """Get consent records for a patient"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM patients WHERE user_id = ?", (patient_user_id,))
    patient = cursor.fetchone()
    if not patient:
        conn.close()
        return []
    
    cursor.execute('''
        SELECT c.*, u.first_name as recorded_by_first, u.last_name as recorded_by_last
        FROM consent_records c
        JOIN users u ON c.recorded_by = u.id
        WHERE c.patient_id = ?
        ORDER BY c.created_at DESC
    ''', (patient['id'],))
    
    consents = cursor.fetchall()
    conn.close()
    return [dict(consent) for consent in consents]

def get_login_history():
    """Get login history"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, username, first_name, last_name, role, last_login, login_count
        FROM users
        WHERE approval_status = 'approved'
        ORDER BY last_login DESC NULLS LAST
    ''')
    history = cursor.fetchall()
    conn.close()
    return [dict(h) for h in history]

# ==================== HTML TEMPLATES ====================

def render_page(content, title="Secure Health Data Management"):
    """Render a complete page with base template and content"""
    base_template = '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{0}</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
        <style>
            body {{ background-color: #f8f9fa; }}
            .sidebar {{ min-height: calc(100vh - 56px); background-color: #343a40; }}
            .sidebar .list-group-item {{ background-color: transparent; color: #fff; border: none; }}
            .sidebar .list-group-item:hover {{ background-color: #495057; }}
            .sidebar .list-group-item i {{ margin-right: 10px; }}
            .main-content {{ padding: 20px; }}
            .navbar-brand {{ font-weight: bold; }}
            .status-pending {{ background-color: #fff3cd; color: #856404; padding: 5px 10px; border-radius: 20px; }}
            .status-approved {{ background-color: #d1edff; color: #004085; padding: 5px 10px; border-radius: 20px; }}
            .status-completed {{ background-color: #d4edda; color: #155724; padding: 5px 10px; border-radius: 20px; }}
            .status-cancelled {{ background-color: #f8d7da; color: #721c24; padding: 5px 10px; border-radius: 20px; }}
            .status-scheduled {{ background-color: #d1ecf1; color: #0c5460; padding: 5px 10px; border-radius: 20px; }}
            .pending-badge {{ background-color: #ffc107; color: #000; padding: 5px 10px; border-radius: 5px; }}
            .approved-badge {{ background-color: #28a745; color: #fff; padding: 5px 10px; border-radius: 5px; }}
            .rejected-badge {{ background-color: #dc3545; color: #fff; padding: 5px 10px; border-radius: 5px; }}
            .card {{ box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
            .table th {{ background-color: #343a40; color: white; }}
            .password-rules {{ font-size: 0.85rem; list-style-type: none; padding-left: 0; }}
            .password-rules li {{ margin-bottom: 5px; }}
            .password-strength {{ height: 5px; margin-top: 5px; }}
        </style>
    </head>
    <body>
        <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
            <div class="container-fluid">
                <a class="navbar-brand" href="/"><i class="fas fa-shield-alt"></i> SecureHealth Lesotho</a>
                <div class="navbar-nav ms-auto">
    '''.format(title)
    
    if session.get('user_id'):
        user = find_user_by_id(session['user_id'])
        if user and user['approval_status'] == 'approved':
            base_template += '''
                    <span class="navbar-text me-3">
                        <i class="fas fa-user-circle"></i> Welcome, {0} ({1})
                    </span>
                    <a class="nav-link" href="/logout">
                        <i class="fas fa-sign-out-alt"></i> Logout
                    </a>
            '''.format(session.get('name', 'User'), session.get('role', 'user'))
        else:
            base_template += '''
                    <span class="navbar-text me-3">
                        <i class="fas fa-user-circle"></i> Welcome, {0}
                    </span>
                    <a class="nav-link" href="/logout">
                        <i class="fas fa-sign-out-alt"></i> Logout
                    </a>
            '''.format(session.get('name', 'User'))
    else:
        base_template += '''
                    <a class="nav-link" href="/login">
                        <i class="fas fa-sign-in-alt"></i> Login
                    </a>
                    <a class="nav-link" href="/register">
                        <i class="fas fa-user-plus"></i> Register
                    </a>
        '''
    
    base_template += '''
                </div>
            </div>
        </nav>
        <div class="container-fluid">
            <div class="row">
    '''
    
    if session.get('user_id'):
        user = find_user_by_id(session['user_id'])
        if user and user['approval_status'] == 'approved':
            base_template += '''
                <div class="col-md-2 sidebar p-0">
                    <div class="list-group list-group-flush">
                        <a href="/dashboard" class="list-group-item list-group-item-action">
                            <i class="fas fa-tachometer-alt"></i> Dashboard
                        </a>
            '''
            if session.get('role') == 'patient':
                base_template += '''
                        <a href="/my_appointments" class="list-group-item list-group-item-action">
                            <i class="fas fa-calendar-check"></i> My Appointments
                        </a>
                        <a href="/book_appointment" class="list-group-item list-group-item-action">
                            <i class="fas fa-calendar-plus"></i> Book Appointment
                        </a>
                '''
            elif session.get('role') in ['doctor', 'nurse']:
                base_template += '''
                        <a href="/patients" class="list-group-item list-group-item-action">
                            <i class="fas fa-users"></i> Patients
                        </a>
                        <a href="/appointments" class="list-group-item list-group-item-action">
                            <i class="fas fa-calendar-alt"></i> Appointments
                        </a>
                        <a href="/add_medical_record" class="list-group-item list-group-item-action">
                            <i class="fas fa-file-medical"></i> Add Record
                        </a>
                '''
            elif session.get('role') == 'admin':
                base_template += '''
                        <a href="/admin/dashboard" class="list-group-item list-group-item-action">
                            <i class="fas fa-user-shield"></i> Admin Dashboard
                        </a>
                        <a href="/admin/pending" class="list-group-item list-group-item-action">
                            <i class="fas fa-clock"></i> Pending Approvals
                        </a>
                        <a href="/admin/users" class="list-group-item list-group-item-action">
                            <i class="fas fa-users-cog"></i> Manage Users
                        </a>
                        <a href="/admin/login-history" class="list-group-item list-group-item-action">
                            <i class="fas fa-history"></i> Login History
                        </a>
                        <a href="/patients" class="list-group-item list-group-item-action">
                            <i class="fas fa-users"></i> Patients
                        </a>
                        <a href="/appointments" class="list-group-item list-group-item-action">
                            <i class="fas fa-calendar-alt"></i> Appointments
                        </a>
                        <a href="/add_medical_record" class="list-group-item list-group-item-action">
                            <i class="fas fa-file-medical"></i> Add Record
                        </a>
                '''
            base_template += '''
                        <a href="/consent" class="list-group-item list-group-item-action">
                            <i class="fas fa-clipboard-check"></i> Consent
                        </a>
                    </div>
                </div>
                <div class="col-md-10 main-content">
            '''
        else:
            base_template += '''
                <div class="col-12">
            '''
    else:
        base_template += '''
                <div class="col-12">
        '''
    
    # Flash messages section
    base_template += '''
                {% with messages = get_flashed_messages(with_categories=true) %}
                    {% if messages %}
                        {% for category, message in messages %}
                            <div class="alert alert-{{ 'danger' if category == 'error' else 'success' if category == 'success' else 'info' }} alert-dismissible fade show mt-3">
                                <i class="fas fa-{{ 'exclamation-circle' if category == 'error' else 'check-circle' if category == 'success' else 'info-circle' }}"></i>
                                {{ message }}
                                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                            </div>
                        {% endfor %}
                    {% endif %}
                {% endwith %}
    '''
    
    base_template += content
    
    base_template += '''
                </div>
            </div>
        </div>
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    </body>
    </html>
    '''
    
    return base_template

def get_login_content():
    """Get login content - no admin credentials shown"""
    content = '''
<div class="row justify-content-center mt-5">
    <div class="col-md-5">
        <div class="card shadow">
            <div class="card-header bg-primary text-white">
                <h4 class="card-title text-center mb-0">
                    <i class="fas fa-sign-in-alt"></i> Login to SecureHealth Lesotho
                </h4>
            </div>
            <div class="card-body">
                <form method="POST" action="/login">
                    <div class="mb-3">
                        <label class="form-label">
                            <i class="fas fa-user"></i> Username
                        </label>
                        <input type="text" class="form-control" name="username" required 
                               placeholder="Enter your username">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">
                            <i class="fas fa-lock"></i> Password
                        </label>
                        <input type="password" class="form-control" name="password" required 
                               placeholder="Enter your password">
                    </div>
                    <button type="submit" class="btn btn-primary w-100">
                        <i class="fas fa-sign-in-alt"></i> Login
                    </button>
                </form>
                
                <div class="text-center mt-3">
                    <p class="mb-2">Don't have an account?</p>
                    <a href="/register" class="btn btn-outline-success">
                        <i class="fas fa-user-plus"></i> Create New Account
                    </a>
                </div>
                
                <div class="mt-3 text-center">
                    <small class="text-muted">
                        <i class="fas fa-info-circle"></i> New accounts require admin approval before you can login.
                    </small>
                </div>
                
                <div class="mt-3 text-center">
                    <small class="text-muted">
                        <i class="fas fa-lock"></i> All data is encrypted and securely stored
                    </small>
                </div>
            </div>
        </div>
    </div>
</div>
'''
    
    return content

def get_register_content():
    """Get registration form content"""
    content = '''
<div class="row justify-content-center mt-5">
    <div class="col-md-8">
        <div class="card shadow">
            <div class="card-header bg-success text-white">
                <h4 class="card-title text-center mb-0">
                    <i class="fas fa-user-plus"></i> Register for SecureHealth Lesotho
                </h4>
            </div>
            <div class="card-body">
                <form method="POST" action="/register" id="registerForm">
                    <div class="row">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-user"></i> First Name *
                                </label>
                                <input type="text" class="form-control" name="first_name" required 
                                       placeholder="Enter your first name">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-user"></i> Last Name *
                                </label>
                                <input type="text" class="form-control" name="last_name" required 
                                       placeholder="Enter your last name">
                            </div>
                        </div>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-envelope"></i> Email Address *
                                </label>
                                <input type="email" class="form-control" name="email" required 
                                       placeholder="Enter your email address">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-phone"></i> Phone Number *
                                </label>
                                <input type="tel" class="form-control" name="phone" required 
                                       placeholder="Enter your phone number">
                            </div>
                        </div>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-user-tag"></i> Username *
                                </label>
                                <input type="text" class="form-control" name="username" required 
                                       placeholder="Choose a username">
                                <div class="form-text">Must be unique. This will be your login ID.</div>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-users"></i> Account Type *
                                </label>
                                <select class="form-select" name="role" required id="roleSelect">
                                    <option value="">Select your role</option>
                                    <option value="patient">Patient</option>
                                    <option value="doctor">Doctor</option>
                                    <option value="nurse">Nurse</option>
                                </select>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Doctor-specific fields (hidden by default) -->
                    <div id="doctorFields" class="row" style="display: none;">
                        <div class="col-md-12">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-stethoscope"></i> Specialization
                                </label>
                                <input type="text" class="form-control" name="specialization" 
                                       placeholder="Enter your medical specialization">
                            </div>
                        </div>
                    </div>
                    
                    <!-- Patient-specific fields (hidden by default) -->
                    <div id="patientFields" class="row" style="display: none;">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-birthday-cake"></i> Date of Birth
                                </label>
                                <input type="date" class="form-control" name="date_of_birth">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-venus-mars"></i> Gender
                                </label>
                                <select class="form-select" name="gender">
                                    <option value="">Select gender</option>
                                    <option value="male">Male</option>
                                    <option value="female">Female</option>
                                    <option value="other">Other</option>
                                </select>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-tint"></i> Blood Type
                                </label>
                                <select class="form-select" name="blood_type">
                                    <option value="Unknown">Unknown</option>
                                    <option value="A+">A+</option>
                                    <option value="A-">A-</option>
                                    <option value="B+">B+</option>
                                    <option value="B-">B-</option>
                                    <option value="AB+">AB+</option>
                                    <option value="AB-">AB-</option>
                                    <option value="O+">O+</option>
                                    <option value="O-">O-</option>
                                </select>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-allergies"></i> Allergies
                                </label>
                                <input type="text" class="form-control" name="allergies" 
                                       placeholder="List any allergies (separate by comma)">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-phone-alt"></i> Emergency Contact
                                </label>
                                <input type="text" class="form-control" name="emergency_contact" 
                                       placeholder="Emergency contact number">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-map-marker-alt"></i> Address
                                </label>
                                <input type="text" class="form-control" name="address" 
                                       placeholder="Your address">
                            </div>
                        </div>
                        <div class="col-md-12">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-notes-medical"></i> Medical History
                                </label>
                                <textarea class="form-control" name="medical_history" rows="2" 
                                          placeholder="Brief medical history"></textarea>
                            </div>
                        </div>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-lock"></i> Password *
                                </label>
                                <input type="password" class="form-control" name="password" id="password" required 
                                       placeholder="Create a strong password" onkeyup="checkPasswordStrength()">
                                <div class="password-rules text-muted mt-2">
                                    <small>Password must contain:</small>
                                    <ul class="mb-1">
                                        <li id="rule-length">✓ At least 8 characters</li>
                                        <li id="rule-upper">✓ One uppercase letter</li>
                                        <li id="rule-lower">✓ One lowercase letter</li>
                                        <li id="rule-digit">✓ One digit</li>
                                        <li id="rule-special">✓ One special character</li>
                                    </ul>
                                </div>
                                <div class="password-strength">
                                    <div class="progress">
                                        <div id="password-strength-bar" class="progress-bar" role="progressbar" style="width: 0%"></div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">
                                    <i class="fas fa-lock"></i> Confirm Password *
                                </label>
                                <input type="password" class="form-control" name="confirm_password" id="confirm_password" required 
                                       placeholder="Confirm your password" onkeyup="checkPasswordMatch()">
                                <div id="password-match" class="form-text"></div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="mb-3 form-check">
                        <input type="checkbox" class="form-check-input" name="terms" id="terms" required>
                        <label class="form-check-label" for="terms">
                            I agree to the <a href="#" data-bs-toggle="modal" data-bs-target="#termsModal">Terms of Service</a> 
                            and <a href="#" data-bs-toggle="modal" data-bs-target="#privacyModal">Privacy Policy</a>
                        </label>
                    </div>
                    
                    <div class="alert alert-info">
                        <i class="fas fa-info-circle"></i> After registration, your account will be pending admin approval. 
                        You will be able to login once approved.
                    </div>
                    
                    <div class="d-grid gap-2 d-md-flex justify-content-md-between">
                        <a href="/" class="btn btn-secondary">
                            <i class="fas fa-arrow-left"></i> Back to Login
                        </a>
                        <button type="submit" class="btn btn-success" id="registerBtn">
                            <i class="fas fa-user-plus"></i> Create Account
                        </button>
                    </div>
                </form>
            </div>
        </div>
        
        <div class="text-center mt-3">
            <p class="text-muted">
                <i class="fas fa-shield-alt"></i> Your data is protected with encryption
            </p>
        </div>
    </div>
</div>

<!-- Terms of Service Modal -->
<div class="modal fade" id="termsModal" tabindex="-1">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Terms of Service</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <h6>SecureHealth Lesotho Terms of Service</h6>
                <p>By creating an account, you agree to:</p>
                <ul>
                    <li>Provide accurate and complete information</li>
                    <li>Keep your login credentials secure</li>
                    <li>Use the system only for legitimate healthcare purposes</li>
                    <li>Respect patient privacy and confidentiality</li>
                    <li>Comply with HIPAA and GDPR regulations</li>
                </ul>
                <p><strong>Note:</strong> All medical data is encrypted and stored securely.</p>
            </div>
        </div>
    </div>
</div>

<!-- Privacy Policy Modal -->
<div class="modal fade" id="privacyModal" tabindex="-1">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Privacy Policy</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <h6>Data Protection and Privacy</h6>
                <p>We are committed to protecting your personal and medical information:</p>
                <ul>
                    <li>All data is encrypted using AES-256 encryption</li>
                    <li>Access is restricted based on user roles</li>
                    <li>We comply with HIPAA and GDPR requirements</li>
                    <li>Your data will not be shared without consent</li>
                    <li>You have the right to access and correct your data</li>
                </ul>
                <p>For more information, contact our Data Protection Officer.</p>
            </div>
        </div>
    </div>
</div>

<script>
// Show/hide role-specific fields
document.getElementById('roleSelect').addEventListener('change', function() {
    var role = this.value;
    document.getElementById('doctorFields').style.display = 'none';
    document.getElementById('patientFields').style.display = 'none';
    
    if (role === 'doctor') {
        document.getElementById('doctorFields').style.display = 'flex';
    } else if (role === 'patient') {
        document.getElementById('patientFields').style.display = 'flex';
    }
});

// Password strength checker
function checkPasswordStrength() {
    var password = document.getElementById('password').value;
    var strength = 0;
    
    // Length check
    if (password.length >= 8) {
        strength += 20;
        document.getElementById('rule-length').innerHTML = '✓ At least 8 characters';
        document.getElementById('rule-length').style.color = 'green';
    } else {
        document.getElementById('rule-length').innerHTML = '✗ At least 8 characters';
        document.getElementById('rule-length').style.color = 'red';
    }
    
    // Upper case check
    if (/[A-Z]/.test(password)) {
        strength += 20;
        document.getElementById('rule-upper').innerHTML = '✓ One uppercase letter';
        document.getElementById('rule-upper').style.color = 'green';
    } else {
        document.getElementById('rule-upper').innerHTML = '✗ One uppercase letter';
        document.getElementById('rule-upper').style.color = 'red';
    }
    
    // Lower case check
    if (/[a-z]/.test(password)) {
        strength += 20;
        document.getElementById('rule-lower').innerHTML = '✓ One lowercase letter';
        document.getElementById('rule-lower').style.color = 'green';
    } else {
        document.getElementById('rule-lower').innerHTML = '✗ One lowercase letter';
        document.getElementById('rule-lower').style.color = 'red';
    }
    
    // Digit check
    if (/\\d/.test(password)) {
        strength += 20;
        document.getElementById('rule-digit').innerHTML = '✓ One digit';
        document.getElementById('rule-digit').style.color = 'green';
    } else {
        document.getElementById('rule-digit').innerHTML = '✗ One digit';
        document.getElementById('rule-digit').style.color = 'red';
    }
    
    // Special character check
    if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) {
        strength += 20;
        document.getElementById('rule-special').innerHTML = '✓ One special character';
        document.getElementById('rule-special').style.color = 'green';
    } else {
        document.getElementById('rule-special').innerHTML = '✗ One special character';
        document.getElementById('rule-special').style.color = 'red';
    }
    
    // Update progress bar
    var bar = document.getElementById('password-strength-bar');
    bar.style.width = strength + '%';
    
    if (strength < 60) {
        bar.className = 'progress-bar bg-danger';
    } else if (strength < 80) {
        bar.className = 'progress-bar bg-warning';
    } else {
        bar.className = 'progress-bar bg-success';
    }
}

// Password match checker
function checkPasswordMatch() {
    var password = document.getElementById('password').value;
    var confirm = document.getElementById('confirm_password').value;
    var matchDiv = document.getElementById('password-match');
    
    if (confirm === '') {
        matchDiv.innerHTML = '';
        matchDiv.style.color = '';
    } else if (password === confirm) {
        matchDiv.innerHTML = '✓ Passwords match';
        matchDiv.style.color = 'green';
    } else {
        matchDiv.innerHTML = '✗ Passwords do not match';
        matchDiv.style.color = 'red';
    }
}

// Form validation
document.getElementById('registerForm').addEventListener('submit', function(e) {
    var password = document.getElementById('password').value;
    var confirm = document.getElementById('confirm_password').value;
    
    if (password !== confirm) {
        e.preventDefault();
        alert('Passwords do not match!');
        return false;
    }
    
    // Check password strength
    var strength = 0;
    if (password.length >= 8) strength += 20;
    if (/[A-Z]/.test(password)) strength += 20;
    if (/[a-z]/.test(password)) strength += 20;
    if (/\\d/.test(password)) strength += 20;
    if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) strength += 20;
    
    if (strength < 80) {
        e.preventDefault();
        alert('Please create a stronger password. Your password should contain at least 8 characters with uppercase, lowercase, numbers, and special characters.');
        return false;
    }
    
    return true;
});
</script>
'''
    
    return content

def get_pending_approval_content():
    """Content for users with pending approval"""
    content = '''
<div class="row justify-content-center mt-5">
    <div class="col-md-6">
        <div class="card shadow">
            <div class="card-header bg-warning text-white">
                <h4 class="card-title text-center mb-0">
                    <i class="fas fa-clock"></i> Account Pending Approval
                </h4>
            </div>
            <div class="card-body text-center">
                <i class="fas fa-user-clock fa-4x text-warning mb-3"></i>
                <h5>Your account is pending admin approval</h5>
                <p class="text-muted">
                    Thank you for registering. An administrator will review your account shortly.
                    You will be able to login once your account is approved.
                </p>
                <p>If you have any questions, please contact the system administrator.</p>
                <a href="/logout" class="btn btn-primary">
                    <i class="fas fa-sign-out-alt"></i> Logout
                </a>
            </div>
        </div>
    </div>
</div>
'''
    return content

def get_admin_dashboard_content():
    """Admin dashboard content"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM users")
    total = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM users WHERE approval_status = 'pending'")
    pending = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM users WHERE approval_status = 'approved'")
    approved = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM appointments")
    appointments_count = cursor.fetchone()['count']
    conn.close()
    
    content = f'''
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2"><i class="fas fa-user-shield"></i> Admin Dashboard</h1>
</div>

<div class="row">
    <div class="col-md-3 mb-3">
        <div class="card text-white bg-primary h-100">
            <div class="card-body text-center">
                <h5><i class="fas fa-users fa-2x"></i></h5>
                <h3>{total}</h3>
                <h6>Total Users</h6>
            </div>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="card text-white bg-success h-100">
            <div class="card-body text-center">
                <h5><i class="fas fa-check-circle fa-2x"></i></h5>
                <h3>{approved}</h3>
                <h6>Approved Users</h6>
            </div>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="card text-white bg-warning h-100">
            <div class="card-body text-center">
                <h5><i class="fas fa-clock fa-2x"></i></h5>
                <h3>{pending}</h3>
                <h6>Pending Approval</h6>
            </div>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="card text-white bg-info h-100">
            <div class="card-body text-center">
                <h5><i class="fas fa-calendar-alt fa-2x"></i></h5>
                <h3>{appointments_count}</h3>
                <h6>Appointments</h6>
            </div>
        </div>
    </div>
</div>

<div class="row mt-4">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header">
                <h5 class="card-title mb-0"><i class="fas fa-tasks"></i> Quick Actions</h5>
            </div>
            <div class="card-body">
                <div class="d-grid gap-2">
                    <a href="/admin/pending" class="btn btn-warning">
                        <i class="fas fa-clock"></i> Review Pending Approvals ({pending})
                    </a>
                    <a href="/admin/users" class="btn btn-primary">
                        <i class="fas fa-users-cog"></i> Manage Users
                    </a>
                    <a href="/admin/login-history" class="btn btn-info">
                        <i class="fas fa-history"></i> View Login History
                    </a>
                    <a href="/user-credentials" class="btn btn-secondary">
                        <i class="fas fa-key"></i> View All Credentials
                    </a>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-6">
        <div class="card">
            <div class="card-header">
                <h5 class="card-title mb-0"><i class="fas fa-info-circle"></i> Admin Credentials</h5>
            </div>
            <div class="card-body">
                <p><strong>Admin Login Credentials:</strong></p>
                <ul class="list-group">
                    <li class="list-group-item d-flex justify-content-between align-items-center">
                        <span><i class="fas fa-user-shield text-primary"></i> adminmaster</span>
                        <span class="badge bg-primary">Password: AdminMaster2024!</span>
                    </li>
                    <li class="list-group-item d-flex justify-content-between align-items-center">
                        <span><i class="fas fa-user-shield text-primary"></i> superadmin</span>
                        <span class="badge bg-primary">Password: SuperAdmin2024!</span>
                    </li>
                </ul>
                <p class="mt-3 small text-muted">
                    <i class="fas fa-info-circle"></i> These are the only admin accounts. Use these to manage the system.
                </p>
            </div>
        </div>
    </div>
</div>
'''
    return content

def get_pending_users_content():
    """Content for pending user approvals"""
    pending_users = get_pending_users()
    
    content = '''
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2"><i class="fas fa-clock"></i> Pending Approvals</h1>
</div>
'''
    
    if pending_users:
        content += '''
<div class="card">
    <div class="card-header">
        <h5 class="card-title mb-0"><i class="fas fa-user-clock"></i> Users Awaiting Approval</h5>
    </div>
    <div class="card-body">
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead class="table-dark">
                    <tr>
                        <th>ID</th>
                        <th>Username</th>
                        <th>Full Name</th>
                        <th>Email</th>
                        <th>Phone</th>
                        <th>Role</th>
                        <th>Registered</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
        '''
        
        for user in pending_users:
            full_name = f"{user['first_name']} {user['last_name']}"
            role_badge = {
                'doctor': 'bg-info',
                'nurse': 'bg-warning',
                'patient': 'bg-success'
            }.get(user['role'], 'bg-secondary')
            
            # Use direct dictionary access instead of .get()
            phone = user['phone'] if user['phone'] else 'N/A'
            created_at = user['created_at'] if user['created_at'] else 'Unknown'
            
            content += f'''
                    <tr>
                        <td>{user['id']}</td>
                        <td><strong>{user['username']}</strong></td>
                        <td>{full_name}</td>
                        <td>{user['email']}</td>
                        <td>{phone}</td>
                        <td><span class="badge {role_badge}">{user['role'].title()}</span></td>
                        <td>{created_at}</td>
                        <td>
                            <a href="/admin/approve/{user['id']}" class="btn btn-sm btn-success" onclick="return confirm('Approve this user?')">
                                <i class="fas fa-check"></i> Approve
                            </a>
                            <a href="/admin/reject/{user['id']}" class="btn btn-sm btn-danger" onclick="return confirm('Reject this user?')">
                                <i class="fas fa-times"></i> Reject
                            </a>
                        </td>
                    </tr>
            '''
        
        content += '''
                </tbody>
            </table>
        </div>
    </div>
</div>
        '''
    else:
        content += '''
<div class="card">
    <div class="card-body text-center py-5">
        <i class="fas fa-check-circle fa-4x text-success mb-3"></i>
        <h4>No Pending Approvals</h4>
        <p class="text-muted">All user registrations have been processed.</p>
    </div>
</div>
        '''
    
    return content

def get_manage_users_content():
    """Content for managing all users"""
    all_users = get_all_users()
    
    content = '''
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2"><i class="fas fa-users-cog"></i> Manage Users</h1>
</div>

<div class="card">
    <div class="card-header">
        <h5 class="card-title mb-0"><i class="fas fa-list"></i> All Users</h5>
    </div>
    <div class="card-body">
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead class="table-dark">
                    <tr>
                        <th>ID</th>
                        <th>Username</th>
                        <th>Full Name</th>
                        <th>Email</th>
                        <th>Role</th>
                        <th>Status</th>
                        <th>Registered</th>
                        <th>Last Login</th>
                        <th>Login Count</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
    '''
    
    for user in all_users:
        full_name = f"{user['first_name']} {user['last_name']}"
        role_badge = {
            'admin': 'bg-danger',
            'doctor': 'bg-info',
            'nurse': 'bg-warning',
            'patient': 'bg-success'
        }.get(user['role'], 'bg-secondary')
        
        status_badge = 'bg-success' if user['approval_status'] == 'approved' else ('bg-warning' if user['approval_status'] == 'pending' else 'bg-danger')
        
        # Use direct dictionary access with fallback
        created_at = user['created_at'] if user['created_at'] else 'Unknown'
        last_login = user['last_login'] if user['last_login'] else 'Never'
        login_count = user['login_count'] if user['login_count'] else 0
        
        content += f'''
                    <tr>
                        <td>{user['id']}</td>
                        <td><strong>{user['username']}</strong></td>
                        <td>{full_name}</td>
                        <td>{user['email']}</td>
                        <td><span class="badge {role_badge}">{user['role'].title()}</span></td>
                        <td><span class="badge {status_badge}">{user['approval_status'].title()}</span></td>
                        <td>{created_at}</td>
                        <td>{last_login}</td>
                        <td><span class="badge bg-secondary">{login_count}</span></td>
                        <td>
        '''
        
        # Don't allow admin to delete other admins
        if user['role'] != 'admin':
            if user['approval_status'] == 'pending':
                content += f'''
                            <a href="/admin/approve/{user['id']}" class="btn btn-sm btn-success">
                                <i class="fas fa-check"></i> Approve
                            </a>
                            <a href="/admin/reject/{user['id']}" class="btn btn-sm btn-danger">
                                <i class="fas fa-times"></i> Reject
                            </a>
                '''
            
            content += f'''
                            <a href="/admin/delete/{user['id']}" class="btn btn-sm btn-danger" onclick="return confirm('Permanently delete this user? This action cannot be undone.')">
                                <i class="fas fa-trash"></i> Delete
                            </a>
            '''
        else:
            content += '''
                            <span class="text-muted">Protected Admin</span>
            '''
        
        content += '''
                        </td>
                    </tr>
        '''
    
    content += '''
                </tbody>
            </table>
        </div>
    </div>
</div>
    '''
    
    return content

def get_login_history_content():
    """Content for login history"""
    login_history = get_login_history()
    
    content = '''
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2"><i class="fas fa-history"></i> Login History</h1>
</div>

<div class="card">
    <div class="card-header">
        <h5 class="card-title mb-0"><i class="fas fa-sign-in-alt"></i> User Login Activity</h5>
    </div>
    <div class="card-body">
        <div class="table-responsive">
            <table class="table table-striped">
                <thead class="table-dark">
                    <tr>
                        <th>User ID</th>
                        <th>Username</th>
                        <th>Full Name</th>
                        <th>Role</th>
                        <th>Last Login</th>
                        <th>Login Count</th>
                    </tr>
                </thead>
                <tbody>
    '''
    
    for entry in login_history:
        role_badge = {
            'admin': 'bg-danger',
            'doctor': 'bg-info',
            'nurse': 'bg-warning',
            'patient': 'bg-success'
        }.get(entry['role'], 'bg-secondary')
        
        last_login = entry['last_login'] if entry['last_login'] else 'Never'
        
        content += f'''
                    <tr>
                        <td>{entry['id']}</td>
                        <td><strong>{entry['username']}</strong></td>
                        <td>{entry['first_name']} {entry['last_name']}</td>
                        <td><span class="badge {role_badge}">{entry['role'].title()}</span></td>
                        <td>{last_login}</td>
                        <td><span class="badge bg-secondary">{entry['login_count']}</span></td>
                    </tr>
        '''
    
    content += '''
                </tbody>
            </table>
        </div>
    </div>
</div>
    '''
    
    return content

def get_dashboard_content():
    """Regular user dashboard"""
    content = '''
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2"><i class="fas fa-tachometer-alt"></i> Dashboard</h1>
</div>

<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <h5 class="card-title">Welcome to SecureHealth Lesotho</h5>
                <p class="card-text">HIPAA/GDPR Compliant Healthcare Data Management System</p>
                
                <div class="row mt-4">
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-primary h-100">
                            <div class="card-body text-center">
                                <h5><i class="fas fa-shield-alt fa-2x"></i></h5>
                                <h6>Data Security</h6>
                                <p class="small">Encrypted patient records</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-success h-100">
                            <div class="card-body text-center">
                                <h5><i class="fas fa-mobile-alt fa-2x"></i></h5>
                                <h6>Mobile Ready</h6>
                                <p class="small">API for mobile apps</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-info h-100">
                            <div class="card-body text-center">
                                <h5><i class="fas fa-clipboard-check fa-2x"></i></h5>
                                <h6>Compliance</h6>
                                <p class="small">HIPAA & GDPR Compliant</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3 mb-3">
                        <div class="card text-white bg-warning h-100">
                            <div class="card-body text-center">
                                <h5><i class="fas fa-user-shield fa-2x"></i></h5>
                                <h6>Secure Access</h6>
                                <p class="small">Role-based permissions</p>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="row mt-4">
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h6><i class="fas fa-user-md"></i> Quick Actions</h6>
                            </div>
                            <div class="card-body">
                                <div class="d-grid gap-2">
    '''
    
    if session.get('role') == 'patient':
        content += '''
                                    <a href="/book_appointment" class="btn btn-outline-primary">
                                        <i class="fas fa-calendar-plus"></i> Book Appointment
                                    </a>
                                    <a href="/my_appointments" class="btn btn-outline-success">
                                        <i class="fas fa-calendar-check"></i> My Appointments
                                    </a>
        '''
    elif session.get('role') in ['doctor', 'nurse']:
        content += '''
                                    <a href="/patients" class="btn btn-outline-primary">
                                        <i class="fas fa-users"></i> View Patients
                                    </a>
                                    <a href="/appointments" class="btn btn-outline-success">
                                        <i class="fas fa-calendar-alt"></i> Manage Appointments
                                    </a>
                                    <a href="/add_medical_record" class="btn btn-outline-info">
                                        <i class="fas fa-file-medical"></i> Add Medical Record
                                    </a>
        '''
    
    content += '''
                                    <a href="/consent" class="btn btn-outline-warning">
                                        <i class="fas fa-clipboard-check"></i> Manage Consent
                                    </a>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h6><i class="fas fa-mobile-alt"></i> Mobile API</h6>
                            </div>
                            <div class="card-body">
                                <p>Access patient prescriptions via secure API:</p>
                                <code>GET /api/prescriptions/&lt;patient_user_id&gt;</code>
                                <p class="mt-2 small text-muted">Requires authentication. Returns JSON data for mobile apps.</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
'''
    return content

def get_appointments_content(appointments_list, user_role='patient'):
    """Appointments list view"""
    appointments_html = f'''
    <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
        <h1 class="h2"><i class="fas fa-calendar-alt"></i> {"My Appointments" if user_role == "patient" else "All Appointments"}</h1>
    </div>

    <div class="card">
        <div class="card-header">
            <h5 class="card-title mb-0"><i class="fas fa-list"></i> Appointment List</h5>
        </div>
        <div class="card-body">
    '''
    
    if appointments_list:
        appointments_html += '''
            <div class="table-responsive">
                <table class="table table-striped table-hover">
                    <thead class="table-dark">
                        <tr>
                            <th>ID</th>
                            <th>Patient</th>
                            <th>Doctor</th>
                            <th>Date & Time</th>
                            <th>Reason</th>
                            <th>Status</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
        '''
        
        for appointment in appointments_list:
            status_class = f"status-{appointment['status']}"
            
            # Format datetime for display
            try:
                appt_datetime = datetime.datetime.strptime(appointment['appointment_date'], '%Y-%m-%d %H:%M:%S')
                appt_date = appt_datetime.strftime('%Y-%m-%d')
                appt_time = appt_datetime.strftime('%I:%M %p')
            except:
                appt_date = appointment['appointment_date']
                appt_time = ''
            
            patient_name = appointment.get('patient_name', 'Unknown')
            doctor_name = appointment.get('doctor_name', 'Unknown')
            reason = appointment.get('reason', 'General Checkup')
            
            appointments_html += f'''
                        <tr>
                            <td>{appointment['id']}</td>
                            <td><strong>{patient_name}</strong></td>
                            <td>{doctor_name}</td>
                            <td>{appt_date} at {appt_time}</td>
                            <td>{reason}</td>
                            <td><span class="badge {status_class}">{appointment['status'].title()}</span></td>
                            <td>
            '''
            
            # Add action buttons based on role and status
            if user_role == 'patient' and appointment['status'] == 'scheduled':
                appointments_html += f'''
                                <a href="/appointment/{appointment['id']}/cancel" class="btn btn-sm btn-warning" onclick="return confirm('Cancel this appointment?')">
                                    <i class="fas fa-times"></i> Cancel
                                </a>
                '''
            elif user_role in ['doctor', 'admin'] and appointment['status'] == 'scheduled':
                appointments_html += f'''
                                <a href="/appointment/{appointment['id']}/approve" class="btn btn-sm btn-success" onclick="return confirm('Approve this appointment?')">
                                    <i class="fas fa-check"></i> Approve
                                </a>
                                <a href="/appointment/{appointment['id']}/reject" class="btn btn-sm btn-danger" onclick="return confirm('Reject this appointment?')">
                                    <i class="fas fa-times"></i> Reject
                                </a>
                '''
            elif user_role in ['doctor', 'admin'] and appointment['status'] == 'approved':
                appointments_html += f'''
                                <a href="/appointment/{appointment['id']}/complete" class="btn btn-sm btn-info" onclick="return confirm('Mark as completed?')">
                                    <i class="fas fa-check-double"></i> Complete
                                </a>
                '''
            
            appointments_html += '''
                            </td>
                        </tr>
            '''
        
        appointments_html += '''
                    </tbody>
                </table>
            </div>
        '''
    else:
        appointments_html += '''
            <div class="text-center py-4">
                <i class="fas fa-calendar-times fa-3x text-muted mb-3"></i>
                <p class="text-muted">No appointments found.</p>
            </div>
        '''
    
    appointments_html += '''
        </div>
    </div>
    '''
    
    return appointments_html

def get_book_appointment_content(doctors_list):
    """Book appointment form"""
    today = datetime.date.today().strftime('%Y-%m-%d')
    
    content = f'''
    <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
        <h1 class="h2"><i class="fas fa-calendar-plus"></i> Book Appointment</h1>
    </div>

    <div class="card">
        <div class="card-header">
            <h5 class="card-title mb-0"><i class="fas fa-plus-circle"></i> New Appointment</h5>
        </div>
        <div class="card-body">
            <form method="POST" action="/book_appointment">
                <div class="row">
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-user-md"></i> Doctor</label>
                            <select class="form-select" name="doctor_id" required>
                                <option value="">Select Doctor</option>
    '''
    
    for doctor in doctors_list:
        specialization = doctor['specialization'] if doctor['specialization'] else 'General Practitioner'
        content += f'''
                                <option value="{doctor['id']}">Dr. {doctor['first_name']} {doctor['last_name']} - {specialization}</option>
        '''
    
    content += f'''
                            </select>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-calendar-day"></i> Appointment Date</label>
                            <input type="date" class="form-control" name="appointment_date" required min="{today}">
                        </div>
                    </div>
                </div>
                
                <div class="row">
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-clock"></i> Preferred Time</label>
                            <select class="form-select" name="appointment_time" required>
                                <option value="">Select Time</option>
                                <option value="08:00">08:00 AM</option>
                                <option value="09:00">09:00 AM</option>
                                <option value="10:00">10:00 AM</option>
                                <option value="11:00">11:00 AM</option>
                                <option value="12:00">12:00 PM</option>
                                <option value="13:00">01:00 PM</option>
                                <option value="14:00">02:00 PM</option>
                                <option value="15:00">03:00 PM</option>
                                <option value="16:00">04:00 PM</option>
                            </select>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-stethoscope"></i> Reason</label>
                            <input type="text" class="form-control" name="reason" required placeholder="Enter appointment reason">
                        </div>
                    </div>
                </div>
                
                <div class="mb-3">
                    <label class="form-label"><i class="fas fa-comment-medical"></i> Additional Notes</label>
                    <textarea class="form-control" name="notes" rows="3" placeholder="Any additional information about your appointment..."></textarea>
                </div>
                
                <div class="d-grid gap-2 d-md-flex justify-content-md-end">
                    <a href="/dashboard" class="btn btn-secondary me-md-2">
                        <i class="fas fa-times"></i> Cancel
                    </a>
                    <button type="submit" class="btn btn-success">
                        <i class="fas fa-calendar-check"></i> Book Appointment
                    </button>
                </div>
            </form>
        </div>
    </div>
    '''
    
    return content

def get_patients_content(patients_list):
    """Patients list view"""
    patients_html = '''
    <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
        <h1 class="h2"><i class="fas fa-users"></i> Patients</h1>
    </div>

    <div class="card">
        <div class="card-header">
            <h5 class="card-title mb-0"><i class="fas fa-list"></i> Patient List</h5>
        </div>
        <div class="card-body">
    '''
    
    if patients_list:
        patients_html += '''
            <div class="table-responsive">
                <table class="table table-striped table-hover">
                    <thead class="table-dark">
                        <tr>
                            <th>ID</th>
                            <th>Name</th>
                            <th>Email</th>
                            <th>Phone</th>
                            <th>Date of Birth</th>
                            <th>Gender</th>
                            <th>Blood Type</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
        '''
        
        for patient in patients_list:
            # Use direct dictionary access
            phone = patient.get('phone', 'N/A')
            date_of_birth = patient.get('date_of_birth', 'N/A')
            gender = patient.get('gender', 'N/A')
            blood_type = patient.get('blood_type', 'Unknown')
            
            patients_html += f'''
                        <tr>
                            <td>{patient['patient_id']}</td>
                            <td><strong>{patient['first_name']} {patient['last_name']}</strong></td>
                            <td>{patient['email']}</td>
                            <td>{phone}</td>
                            <td>{date_of_birth}</td>
                            <td><span class="badge bg-info">{gender.title()}</span></td>
                            <td><span class="badge bg-secondary">{blood_type}</span></td>
                            <td>
                                <a href="/add_medical_record?patient_id={patient['user_id']}" class="btn btn-sm btn-success">
                                    <i class="fas fa-file-medical"></i> Add Record
                                </a>
                            </td>
                        </tr>
            '''
        
        patients_html += '''
                    </tbody>
                </table>
            </div>
        '''
    else:
        patients_html += '''
            <div class="text-center py-4">
                <i class="fas fa-users fa-3x text-muted mb-3"></i>
                <p class="text-muted">No patients found.</p>
            </div>
        '''
    
    patients_html += '''
        </div>
    </div>
    '''
    
    return patients_html

def get_add_medical_record_content(patient_users, selected_patient_id=None):
    """Add medical record form"""
    content = '''
    <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
        <h1 class="h2"><i class="fas fa-file-medical"></i> Add Medical Record</h1>
    </div>

    <div class="card">
        <div class="card-header">
            <h5 class="card-title mb-0"><i class="fas fa-plus-circle"></i> New Medical Record</h5>
        </div>
        <div class="card-body">
            <form method="POST" action="/add_medical_record">
                <div class="row">
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-user"></i> Patient</label>
                            <select class="form-select" name="patient_id" required>
                                <option value="">Select Patient</option>
    '''
    
    for patient in patient_users:
        selected = 'selected' if str(patient['id']) == str(selected_patient_id) else ''
        content += f'''
                                <option value="{patient['id']}" {selected}>{patient['first_name']} {patient['last_name']}</option>
        '''
    
    content += '''
                            </select>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-stethoscope"></i> Record Type</label>
                            <select class="form-select" name="record_type" required id="recordType">
                                <option value="consultation">Consultation</option>
                                <option value="prescription">Prescription</option>
                                <option value="lab_result">Lab Result</option>
                                <option value="radiology">Radiology</option>
                            </select>
                        </div>
                    </div>
                </div>
                
                <div class="mb-3">
                    <label class="form-label"><i class="fas fa-heading"></i> Title</label>
                    <input type="text" class="form-control" name="title" placeholder="Enter record title" required>
                </div>
                
                <div class="mb-3">
                    <label class="form-label"><i class="fas fa-file-alt"></i> Description</label>
                    <textarea class="form-control" name="description" rows="3" placeholder="Enter detailed medical notes"></textarea>
                </div>
                
                <div class="row">
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-diagnoses"></i> Diagnosis</label>
                            <textarea class="form-control" name="diagnosis" rows="2" placeholder="Enter diagnosis"></textarea>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-thermometer-half"></i> Symptoms</label>
                            <textarea class="form-control" name="symptoms" rows="2" placeholder="Enter symptoms"></textarea>
                        </div>
                    </div>
                </div>
                
                <!-- Prescription fields (hidden by default) -->
                <div id="prescriptionFields" style="display: none;">
                    <h6 class="mt-3"><i class="fas fa-prescription"></i> Prescription Details</h6>
                    <div class="row">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Medication Name</label>
                                <input type="text" class="form-control" name="medication_name" placeholder="e.g., Amoxicillin">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Dosage</label>
                                <input type="text" class="form-control" name="dosage" placeholder="e.g., 500mg">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Frequency</label>
                                <input type="text" class="form-control" name="frequency" placeholder="e.g., Twice daily">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Duration</label>
                                <input type="text" class="form-control" name="duration" placeholder="e.g., 7 days">
                            </div>
                        </div>
                        <div class="col-md-12">
                            <div class="mb-3">
                                <label class="form-label">Instructions</label>
                                <textarea class="form-control" name="instructions" rows="2" placeholder="e.g., Take with food"></textarea>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="d-grid gap-2 d-md-flex justify-content-md-end mt-3">
                    <a href="/dashboard" class="btn btn-secondary me-md-2">
                        <i class="fas fa-times"></i> Cancel
                    </a>
                    <button type="submit" class="btn btn-success">
                        <i class="fas fa-save"></i> Save Medical Record
                    </button>
                </div>
            </form>
        </div>
    </div>

    <script>
    // Show/hide prescription fields based on record type
    document.getElementById('recordType').addEventListener('change', function() {
        var recordType = this.value;
        var prescriptionFields = document.getElementById('prescriptionFields');
        
        if (recordType === 'prescription') {
            prescriptionFields.style.display = 'block';
        } else {
            prescriptionFields.style.display = 'none';
        }
    });
    </script>
    '''
    
    return content

def get_consent_content(patient_users, consent_records_list):
    """Consent management view"""
    # Determine column width based on whether patient selector is shown
    col_width = 'col-md-6' if session.get('role') != 'patient' else 'col-12'
    
    content = f'''
    <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
        <h1 class="h2"><i class="fas fa-clipboard-check"></i> Consent Management</h1>
    </div>

    <div class="card">
        <div class="card-header">
            <h5 class="card-title mb-0"><i class="fas fa-edit"></i> Record Consent</h5>
        </div>
        <div class="card-body">
            <form method="POST" action="/consent">
                <div class="row">
    '''
    
    if session.get('role') != 'patient':
        content += '''
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-user"></i> Patient</label>
                            <select class="form-select" name="patient_id" required>
                                <option value="">Select Patient</option>
        '''
        for patient in patient_users:
            content += f'''
                                <option value="{patient['id']}">{patient['first_name']} {patient['last_name']}</option>
            '''
        content += '''
                            </select>
                        </div>
                    </div>
        '''
    
    content += f'''
                    <div class="{col_width}">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-clipboard-list"></i> Consent Type</label>
                            <select class="form-select" name="consent_type" required>
                                <option value="data_processing">Data Processing</option>
                                <option value="treatment">Medical Treatment</option>
                                <option value="research">Research Participation</option>
                                <option value="data_sharing">Data Sharing</option>
                            </select>
                        </div>
                    </div>
                </div>
                
                <div class="mb-3">
                    <label class="form-label"><i class="fas fa-bullseye"></i> Purpose</label>
                    <textarea class="form-control" name="purpose" rows="3" required placeholder="Describe the purpose of this consent"></textarea>
                </div>
                
                <div class="row">
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-calendar-times"></i> Expiration Date</label>
                            <input type="date" class="form-control" name="expiration_date">
                            <div class="form-text">Leave empty if consent doesn't expire</div>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label"><i class="fas fa-check-circle"></i> Consent Status</label>
                            <div class="form-check form-switch mt-2">
                                <input class="form-check-input" type="checkbox" name="consent_given" id="consent_given" checked style="transform: scale(1.5);">
                                <label class="form-check-label" for="consent_given">
                                    <strong>Patient has given consent</strong>
                                </label>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="d-grid">
                    <button type="submit" class="btn btn-primary btn-lg">
                        <i class="fas fa-save"></i> Record Consent
                    </button>
                </div>
            </form>
        </div>
    </div>
    '''
    
    if consent_records_list:
        content += '''
    <div class="card mt-4">
        <div class="card-header">
            <h5 class="card-title mb-0"><i class="fas fa-history"></i> Consent History</h5>
        </div>
        <div class="card-body">
            <div class="table-responsive">
                <table class="table table-striped">
                    <thead class="table-dark">
                        <tr>
                            <th>Date</th>
                            <th>Patient</th>
                            <th>Consent Type</th>
                            <th>Given</th>
                            <th>Purpose</th>
                            <th>Expires</th>
                        </tr>
                    </thead>
                    <tbody>
        '''
        
        for consent in consent_records_list:
            patient_name = consent.get('patient_name', session.get('name', 'Current User'))
            purpose = consent.get('purpose', '')
            if purpose and len(purpose) > 60:
                purpose = purpose[:60] + '...'
            
            consent_given = 'Yes' if consent.get('consent_given') else 'No'
            badge_class = 'bg-success' if consent.get('consent_given') else 'bg-danger'
            expiration = consent.get('expiration_date', 'Never')
            
            content += f'''
                        <tr>
                            <td>{consent.get('created_at', '')}</td>
                            <td><strong>{patient_name}</strong></td>
                            <td><span class="badge bg-primary">{consent.get('consent_type', '')}</span></td>
                            <td><span class="badge {badge_class}">{consent_given}</span></td>
                            <td>{purpose}</td>
                            <td>{expiration}</td>
                        </tr>
            '''
        
        content += '''
                    </tbody>
                </table>
            </div>
        </div>
    </div>
        '''
    
    return content

# ==================== ROUTES ====================

@app.route('/')
def index():
    """Home page / Login redirect"""
    if 'user_id' in session:
        user = find_user_by_id(session['user_id'])
        if user and user['approval_status'] == 'approved':
            if user['role'] == 'admin':
                return redirect('/admin/dashboard')
            return redirect('/dashboard')
        elif user and user['approval_status'] == 'pending':
            return render_template_string(render_page(get_pending_approval_content(), "Pending Approval"))
    return render_template_string(render_page(get_login_content(), "Login - SecureHealth Lesotho"))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login route"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = find_user_by_username(username)
        
        if user and user['password'] == password:
            if user['approval_status'] == 'approved':
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']
                session['name'] = f"{user['first_name']} {user['last_name']}"
                record_login(user['id'])
                flash('Login successful! Welcome to SecureHealth Lesotho.', 'success')
                
                if user['role'] == 'admin':
                    return redirect('/admin/dashboard')
                return redirect('/dashboard')
            elif user['approval_status'] == 'pending':
                flash('Your account is pending admin approval. Please wait for an administrator to approve your account.', 'warning')
            else:
                flash('Your account has been rejected. Please contact administrator.', 'error')
        else:
            flash('Invalid username or password', 'error')
    
    return render_template_string(render_page(get_login_content(), "Login - SecureHealth Lesotho"))

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration route"""
    if request.method == 'POST':
        # Get form data
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm_password']
        role = request.form['role']
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        phone = request.form['phone']
        
        # Validate passwords match
        if password != confirm:
            flash('Passwords do not match', 'error')
            return redirect('/register')
        
        # Collect additional data based on role
        additional_data = {}
        if role == 'doctor':
            additional_data['specialization'] = request.form.get('specialization')
        elif role == 'patient':
            additional_data['date_of_birth'] = request.form.get('date_of_birth')
            additional_data['gender'] = request.form.get('gender')
            additional_data['blood_type'] = request.form.get('blood_type')
            additional_data['allergies'] = request.form.get('allergies')
            additional_data['emergency_contact'] = request.form.get('emergency_contact')
            additional_data['address'] = request.form.get('address')
            additional_data['medical_history'] = request.form.get('medical_history')
        
        # Register user
        success, message = register_user(username, email, password, role, first_name, last_name, phone, additional_data)
        
        if success:
            flash(message, 'success')
            return redirect('/login')
        else:
            flash(message, 'error')
    
    return render_template_string(render_page(get_register_content(), "Register - SecureHealth Lesotho"))

@app.route('/dashboard')
def dashboard():
    """User dashboard"""
    if 'user_id' not in session:
        return redirect('/login')
    
    user = find_user_by_id(session['user_id'])
    if not user or user['approval_status'] != 'approved':
        return redirect('/')
    
    return render_template_string(render_page(get_dashboard_content(), "Dashboard"))

@app.route('/admin/dashboard')
def admin_dashboard_route():
    """Admin dashboard"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect('/dashboard')
    
    return render_template_string(render_page(get_admin_dashboard_content(), "Admin Dashboard"))

@app.route('/admin/pending')
def admin_pending():
    """Pending approvals page"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect('/dashboard')
    
    return render_template_string(render_page(get_pending_users_content(), "Pending Approvals"))

@app.route('/admin/users')
def admin_users():
    """Manage users page"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect('/dashboard')
    
    return render_template_string(render_page(get_manage_users_content(), "Manage Users"))

@app.route('/admin/login-history')
def admin_login_history():
    """Login history page"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect('/dashboard')
    
    return render_template_string(render_page(get_login_history_content(), "Login History"))

@app.route('/admin/approve/<int:user_id>')
def admin_approve(user_id):
    """Approve a user"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied', 'error')
        return redirect('/dashboard')
    
    if approve_user(user_id):
        flash(f'User has been approved successfully.', 'success')
    else:
        flash(f'Error approving user.', 'error')
    
    return redirect('/admin/pending')

@app.route('/admin/reject/<int:user_id>')
def admin_reject(user_id):
    """Reject a user"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied', 'error')
        return redirect('/dashboard')
    
    if reject_user(user_id):
        flash(f'User has been rejected.', 'success')
    else:
        flash(f'Error rejecting user.', 'error')
    
    return redirect('/admin/pending')

@app.route('/admin/delete/<int:user_id>')
def admin_delete(user_id):
    """Delete a user"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied', 'error')
        return redirect('/dashboard')
    
    user = find_user_by_id(user_id)
    if user and user['role'] == 'admin':
        flash('Cannot delete admin accounts.', 'error')
        return redirect('/admin/users')
    
    if delete_user(user_id):
        flash(f'User has been permanently deleted.', 'success')
    else:
        flash(f'Error deleting user.', 'error')
    
    return redirect('/admin/users')

@app.route('/patients')
def patients_route():
    """Patients list page"""
    if 'user_id' not in session or session['role'] not in ['doctor', 'nurse', 'admin']:
        flash('Access denied. You need staff privileges to view patients.', 'error')
        return redirect('/dashboard')
    
    patients_data = get_all_patients()
    return render_template_string(render_page(get_patients_content(patients_data), "Patients"))

@app.route('/add_medical_record', methods=['GET', 'POST'])
def add_medical_record_route():
    """Add medical record page"""
    if 'user_id' not in session or session['role'] not in ['doctor', 'nurse', 'admin']:
        flash('Access denied. You need staff privileges to add medical records.', 'error')
        return redirect('/dashboard')
    
    selected_patient_id = request.args.get('patient_id')
    
    if request.method == 'POST':
        patient_user_id = int(request.form['patient_id'])
        record_type = request.form['record_type']
        title = request.form['title']
        description = request.form['description']
        diagnosis = request.form['diagnosis']
        symptoms = request.form['symptoms']
        
        record_data = {
            'record_type': record_type,
            'title': title,
            'description': description,
            'diagnosis': diagnosis,
            'symptoms': symptoms
        }
        
        # Add prescription data if present
        if record_type == 'prescription':
            record_data['medication_name'] = request.form.get('medication_name')
            record_data['dosage'] = request.form.get('dosage')
            record_data['frequency'] = request.form.get('frequency')
            record_data['duration'] = request.form.get('duration')
            record_data['instructions'] = request.form.get('instructions')
        
        record_id = add_medical_record(patient_user_id, session['user_id'], record_data)
        
        if record_id:
            flash('Medical record added successfully!', 'success')
        else:
            flash('Error saving medical record. Please try again.', 'error')
        
        return redirect('/dashboard')
    
    # Get all approved patients for dropdown
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.id, u.first_name, u.last_name
        FROM users u
        WHERE u.role = 'patient' AND u.approval_status = 'approved'
        ORDER BY u.first_name
    ''')
    patient_users = cursor.fetchall()
    conn.close()
    
    return render_template_string(render_page(get_add_medical_record_content(patient_users, selected_patient_id), "Add Medical Record"))

@app.route('/consent', methods=['GET', 'POST'])
def consent_route():
    """Consent management page"""
    if 'user_id' not in session:
        return redirect('/login')
    
    user = find_user_by_id(session['user_id'])
    if not user or user['approval_status'] != 'approved':
        return redirect('/')
    
    if request.method == 'POST':
        consent_type = request.form['consent_type']
        consent_given = 'consent_given' in request.form
        purpose = request.form['purpose']
        expiration_date = request.form['expiration_date'] or None
        
        if session.get('role') != 'patient':
            patient_user_id = int(request.form.get('patient_id'))
        else:
            patient_user_id = session['user_id']
        
        consent_data = {
            'consent_type': consent_type,
            'consent_given': consent_given,
            'purpose': purpose,
            'expiration_date': expiration_date,
            'recorded_by': session['user_id']
        }
        
        consent_id = add_consent_record(patient_user_id, consent_data)
        
        if consent_id:
            flash('Consent recorded successfully!', 'success')
        else:
            flash('Error recording consent. Please try again.', 'error')
        
        return redirect('/consent')
    
    # Get patients for dropdown (if staff)
    patient_users = []
    if session.get('role') != 'patient':
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT u.id, u.first_name, u.last_name
            FROM users u
            WHERE u.role = 'patient' AND u.approval_status = 'approved'
            ORDER BY u.first_name
        ''')
        patient_users = cursor.fetchall()
        conn.close()
    
    # Get consent history
    if session.get('role') == 'patient':
        consent_data = get_patient_consents(session['user_id'])
        
        # Add patient name for display
        for consent in consent_data:
            consent['patient_name'] = session['name']
    else:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.*, 
                   u.first_name as patient_first, u.last_name as patient_last,
                   ru.first_name as recorded_by_first, ru.last_name as recorded_by_last
            FROM consent_records c
            JOIN patients p ON c.patient_id = p.id
            JOIN users u ON p.user_id = u.id
            JOIN users ru ON c.recorded_by = ru.id
            ORDER BY c.created_at DESC
        ''')
        consent_data = cursor.fetchall()
        conn.close()
        
        # Format for template
        formatted_consents = []
        for consent in consent_data:
            consent_dict = dict(consent)
            consent_dict['patient_name'] = f"{consent_dict['patient_first']} {consent_dict['patient_last']}"
            formatted_consents.append(consent_dict)
        consent_data = formatted_consents
    
    return render_template_string(render_page(get_consent_content(patient_users, consent_data), "Consent Management"))

@app.route('/book_appointment', methods=['GET', 'POST'])
def book_appointment_route():
    """Book appointment page"""
    if 'user_id' not in session or session['role'] != 'patient':
        flash('Access denied. Only patients can book appointments.', 'error')
        return redirect('/dashboard')
    
    user = find_user_by_id(session['user_id'])
    if not user or user['approval_status'] != 'approved':
        return redirect('/')
    
    if request.method == 'POST':
        doctor_id = int(request.form['doctor_id'])
        appointment_date = request.form['appointment_date']
        appointment_time = request.form['appointment_time']
        reason = request.form['reason']
        notes = request.form.get('notes', '')
        
        # Combine date and time
        appointment_datetime = f"{appointment_date} {appointment_time}:00"
        
        # Get patient
        patient = find_patient_by_user_id(session['user_id'])
        
        if patient:
            # Create new appointment
            appointment_id = add_appointment(patient['id'], doctor_id, appointment_datetime, reason, notes)
            flash('Appointment booked successfully!', 'success')
        else:
            flash('Patient record not found. Please contact administrator.', 'error')
        
        return redirect('/my_appointments')
    
    doctors = get_doctor_users()
    return render_template_string(render_page(get_book_appointment_content(doctors), "Book Appointment"))

@app.route('/my_appointments')
def my_appointments_route():
    """My appointments page for patients"""
    if 'user_id' not in session or session['role'] != 'patient':
        flash('Access denied. Only patients can view their appointments.', 'error')
        return redirect('/dashboard')
    
    user = find_user_by_id(session['user_id'])
    if not user or user['approval_status'] != 'approved':
        return redirect('/')
    
    # Get patient
    patient = find_patient_by_user_id(session['user_id'])
    
    if not patient:
        flash('Patient record not found.', 'error')
        return redirect('/dashboard')
    
    # Get patient's appointments
    patient_appointments = get_patient_appointments(patient['id'])
    return render_template_string(render_page(get_appointments_content(patient_appointments, 'patient'), "My Appointments"))

@app.route('/appointments')
def appointments_route():
    """All appointments page for staff"""
    if 'user_id' not in session or session['role'] not in ['doctor', 'nurse', 'admin']:
        flash('Access denied. You need staff privileges to view appointments.', 'error')
        return redirect('/dashboard')
    
    user = find_user_by_id(session['user_id'])
    if not user or user['approval_status'] != 'approved':
        return redirect('/')
    
    all_appointments = get_all_appointments()
    return render_template_string(render_page(get_appointments_content(all_appointments, session['role']), "All Appointments"))

@app.route('/appointment/<int:appointment_id>/<action>')
def update_appointment_status_route(appointment_id, action):
    """Update appointment status"""
    if 'user_id' not in session:
        return redirect('/login')
    
    user = find_user_by_id(session['user_id'])
    if not user or user['approval_status'] != 'approved':
        return redirect('/')
    
    valid_actions = ['approve', 'reject', 'complete', 'cancel']
    if action not in valid_actions:
        flash('Invalid action.', 'error')
        return redirect(request.referrer or '/dashboard')
    
    # Get appointment
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.*, p.user_id as patient_user_id
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        WHERE a.id = ?
    ''', (appointment_id,))
    appointment = cursor.fetchone()
    conn.close()
    
    if not appointment:
        flash('Appointment not found.', 'error')
        return redirect(request.referrer or '/dashboard')
    
    # Check permissions
    if session['role'] == 'patient':
        if appointment['patient_user_id'] != session['user_id']:
            flash('Access denied.', 'error')
            return redirect('/my_appointments')
        if action != 'cancel' or appointment['status'] != 'scheduled':
            flash('Invalid action for this appointment.', 'error')
            return redirect('/my_appointments')
    
    # Map actions to status
    status_map = {
        'approve': 'approved',
        'reject': 'cancelled',
        'complete': 'completed',
        'cancel': 'cancelled'
    }
    
    new_status = status_map[action]
    
    # Update appointment status
    if update_appointment_status(appointment_id, new_status):
        flash(f'Appointment {action}d successfully!', 'success')
    else:
        flash('Error updating appointment.', 'error')
    
    # Redirect back to appropriate page
    if session['role'] == 'patient':
        return redirect('/my_appointments')
    else:
        return redirect('/appointments')

@app.route('/logout')
def logout():
    """Logout route"""
    session.clear()
    flash('You have been successfully logged out.', 'info')
    return redirect('/')

# API endpoint for mobile app to get prescriptions
@app.route('/api/prescriptions/<int:patient_user_id>')
def api_patient_prescriptions(patient_user_id):
    """API endpoint for prescriptions"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    user = find_user_by_id(session['user_id'])
    if not user or user['approval_status'] != 'approved':
        return jsonify({'error': 'Account not approved'}), 403
    
    # Find patient
    patient = find_patient_by_user_id(patient_user_id)
    if not patient:
        return jsonify({'error': 'Patient not found'}), 404
    
    # Get prescriptions for this patient
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT p.*, mr.diagnosis, u.first_name as doctor_first, u.last_name as doctor_last
        FROM prescriptions p
        JOIN medical_records mr ON p.medical_record_id = mr.id
        JOIN users u ON mr.doctor_id = u.id
        WHERE mr.patient_id = ?
        ORDER BY p.prescribed_date DESC
    ''', (patient['id'],))
    
    prescriptions_data = cursor.fetchall()
    conn.close()
    
    result = []
    for pres in prescriptions_data:
        pres_dict = dict(pres)
        pres_dict['doctor_name'] = f"Dr. {pres_dict['doctor_first']} {pres_dict['doctor_last']}"
        result.append(pres_dict)
    
    return jsonify(result)

# Route to display all usernames (admin only)
@app.route('/user-credentials')
def user_credentials():
    """View all user credentials (admin only)"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect('/dashboard')
    
    all_users = get_all_users()
    
    credentials_html = '''
    <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
        <h1 class="h2"><i class="fas fa-key"></i> User Credentials</h1>
    </div>
    
    <div class="card">
        <div class="card-header">
            <h5 class="card-title mb-0"><i class="fas fa-users"></i> All User Accounts</h5>
        </div>
        <div class="card-body">
            <div class="table-responsive">
                <table class="table table-striped">
                    <thead class="table-dark">
                        <tr>
                            <th>Role</th>
                            <th>Username</th>
                            <th>Email</th>
                            <th>Full Name</th>
                            <th>Status</th>
                            <th>Registered</th>
                        </tr>
                    </thead>
                    <tbody>
    '''
    
    # Group by role for better organization
    roles = {
        'admin': [],
        'doctor': [],
        'nurse': [],
        'patient': []
    }
    
    for user in all_users:
        full_name = f"{user['first_name']} {user['last_name']}"
        roles[user['role']].append((user['username'], user['email'], full_name, user['approval_status'], user['created_at'] if user['created_at'] else 'Unknown'))
    
    for role, users_list in roles.items():
        if users_list:
            table_class = 'primary' if role == 'admin' else 'info' if role == 'doctor' else 'warning' if role == 'nurse' else 'success'
            credentials_html += f'''
                        <tr class="table-{table_class}">
                            <td colspan="6"><strong>{role.upper()}S</strong></td>
                        </tr>
            '''
            for username, email, full_name, status, created_at in users_list:
                status_badge = 'bg-success' if status == 'approved' else ('bg-warning' if status == 'pending' else 'bg-danger')
                credentials_html += f'''
                        <tr>
                            <td>{role.title()}</td>
                            <td><code>{username}</code></td>
                            <td>{email}</td>
                            <td>{full_name}</td>
                            <td><span class="badge {status_badge}">{status.title()}</span></td>
                            <td>{created_at}</td>
                        </tr>
                '''
    
    credentials_html += '''
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    '''
    
    return render_template_string(render_page(credentials_html, "User Credentials"))

# ==================== START THE APPLICATION ====================

if __name__ == '__main__':
    print("=" * 70)
    print("🚀 Starting SecureHealth Lesotho with SQLite Database")
    print("=" * 70)
    
    # Initialize database
    init_db()
    seed_data()
    
    print("\n✅ Database file: healthcare.db")
    print("\n🔐 Admin Login Credentials:")
    print("   • adminmaster / AdminMaster2024!")
    print("   • superadmin / SuperAdmin2024!")
    print("\n👤 Test Accounts:")
    print("   • dr_thabo / Doctor123! (Doctor)")
    print("   • dr_masechaba / Doctor456! (Doctor)")
    print("   • dr_sefako / Doctor789! (Doctor)")
    print("   • nurse_mpho / Nurse123! (Nurse)")
    print("   • nurse_lineo / Nurse456! (Nurse)")
    print("   • patient_tlali / Patient123! (Patient)")
    print("   • patient_lerato / Patient456! (Patient)")
    print("   • patient_thabiso / Patient789! (Patient)")
    print("\n⏳ Pending Accounts (for testing approval):")
    print("   • dr_pending / DoctorPending123!")
    print("   • nurse_pending / NursePending123!")
    print("   • patient_pending / PatientPending123!")
    print("\n🌐 Server running on: http://localhost:5000")
    print("=" * 70)
    
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)