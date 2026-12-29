import logging
import os
import secrets
import time
from functools import wraps
from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from models.credentials import get_hash, set_hash
from models.state import read_state, write_state

bp = Blueprint('auth', __name__)

# Brute force protection: 5 wrong tries = wait 60 seconds
failures = {}


def is_locked(key):
    count, last = failures.get(key, (0, 0))
    if time.time() - last > 60:
        failures.pop(key, None)
        return False
    return count >= 5


def record_failure(key):
    count, _ = failures.get(key, (0, 0))
    failures[key] = (count + 1, time.time())
    logging.warning('Failed login for %r from %s', key, request.remote_addr)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('user'):
            return jsonify({'error': 'Authentication required'}), 401
        return fn(*args, **kwargs)
    return wrapper


@bp.post('/api/staff-login')
def staff_login():
    data = request.get_json(silent=True) or {}
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    if is_locked(email):
        return jsonify({'error': 'Too many attempts. Wait 60 seconds.'}), 429
    state = read_state() or {}
    user = next((u for u in state.get('users', [])
                 if str(u.get('email', '')).lower() == email
                 and u.get('status') == 'Active'), None)
    stored = get_hash(email)
    if not user or not stored or not check_password_hash(stored, password):
        record_failure(email)
        return jsonify({'error': 'Invalid credentials'}), 401
    failures.pop(email, None)
    session.clear()
    session['user'] = {'id': user.get('id'), 'role': user.get('role')}
    return jsonify({'user': user})


@bp.post('/api/patient-login')
def patient_login():
    data = request.get_json(silent=True) or {}
    patient_id = str(data.get('id', '')).strip().upper()
    password = str(data.get('password', ''))
    if is_locked(patient_id):
        return jsonify({'error': 'Too many attempts. Wait 60 seconds.'}), 429
    state = read_state() or {}
    patient = next((p for p in state.get('patients', [])
                    if str(p.get('id', '')).upper() == patient_id), None)
    stored = get_hash(patient_id)
    if not patient or not stored or not check_password_hash(stored, password):
        record_failure(patient_id)
        return jsonify({'error': 'Invalid patient ID or password'}), 401
    failures.pop(patient_id, None)
    session.clear()
    session['patient'] = {'id': patient.get('id')}
    return jsonify({'patient': patient})


@bp.post('/api/register-patient')
def register_patient():
    data = request.get_json(silent=True) or {}
    fields = {k: str(data.get(k) or '').strip()[:40]
              for k in ('name', 'phone', 'emergencyName', 'emergencyPhone')}
    password = str(data.get('password', ''))
    if not all(fields.values()) or len(password) < 8:
        return jsonify({'error': 'Fill in all fields. Password needs 8 characters or more.'}), 400
    state = read_state() or {}
    patients = state.setdefault('patients', [])
    digits = lambda v: ''.join(c for c in str(v) if c.isdigit())
    if any(digits(p.get('phone')) == digits(fields['phone']) for p in patients):
        return jsonify({'error': 'An account with this phone number already exists.'}), 409
    number = int(state.get('nextPatientNum') or len(patients) + 1)
    patient = {'id': f'PT-{number:03d}', **fields, 'dob': '', 'careStatus': 'General Wellness',
               'status': 'Active', 'blood': 'O+', 'allergies': 'None', 'vitals': '',
               'encounters': [], 'historyFileName': str(data.get('historyFileName') or '')[:100] or None}
    patients.append(patient)
    state['nextPatientNum'] = number + 1
    set_hash(patient['id'], generate_password_hash(password))
    write_state(state)
    return jsonify({'patient': patient})


# One-time reset codes: {patient_id: [code_hash, time_sent, tries]}
reset_codes = {}


@bp.post('/api/forgot-password')
def forgot_password():
    data = request.get_json(silent=True) or {}
    patient_id = str(data.get('id', '')).strip().upper()[:20]
    digits = lambda v: ''.join(c for c in str(v) if c.isdigit())
    phone = digits(data.get('phone', ''))
    patient = next((p for p in (read_state() or {}).get('patients', [])
                    if p.get('id') == patient_id and len(phone) >= 11
                    # last 11 digits, so +86 is optional
                    and digits(p.get('phone'))[-11:] == phone[-11:]), None)
    old = reset_codes.get(patient_id)
    answer = {'ok': True}
    if patient and not (old and time.time() - old[1] < 60):
        code = f'{secrets.randbelow(1000000):06d}'
        reset_codes[patient_id] = [generate_password_hash(code), time.time(), 0]
        # DEMO ONLY: a real app sends this by SMS and never prints it
        print(f'[DEMO SMS] to {patient.get("phone")}: your CarePoint code is {code}', flush=True)
        # Demo mode only: show the code in the browser. Never turn this on for real patients
        if os.environ.get('CAREPOINT_DEMO') == '1':
            answer['demoCode'] = code
    # Same answer either way, so nobody can discover which accounts exist (except in demo mode)
    return jsonify(answer)


@bp.post('/api/reset-password')
def reset_password():
    data = request.get_json(silent=True) or {}
    patient_id = str(data.get('id', '')).strip().upper()[:20]
    password = str(data.get('password', ''))
    if len(password) < 8:
        return jsonify({'error': 'Password needs 8 characters or more.'}), 400
    entry = reset_codes.get(patient_id)
    if not entry or time.time() - entry[1] > 300 or entry[2] >= 3:
        return jsonify({'error': 'Code is wrong or expired. Ask for a new one.'}), 400
    entry[2] += 1
    if not check_password_hash(entry[0], str(data.get('code', '')).strip()):
        return jsonify({'error': 'Code is wrong or expired. Ask for a new one.'}), 400
    reset_codes.pop(patient_id)
    failures.pop(patient_id, None)
    set_hash(patient_id, generate_password_hash(password))
    return jsonify({'ok': True})


@bp.post('/api/patient-password')
@login_required
def patient_password():
    if session['user'].get('role') not in ('Admin', 'Receptionist'):
        return jsonify({'error': 'Only Admin or Receptionist can do this.'}), 403
    data = request.get_json(silent=True) or {}
    patient_id = str(data.get('id', '')).strip().upper()
    password = str(data.get('password', ''))
    patients = (read_state() or {}).get('patients', [])
    if len(password) < 8 or not any(p.get('id') == patient_id for p in patients):
        return jsonify({'error': 'Password needs 8 characters or more, for a saved patient.'}), 400
    set_hash(patient_id, generate_password_hash(password))
    return jsonify({'ok': True})


@bp.post('/api/logout')
def logout():
    session.clear()
    return jsonify({'ok': True})