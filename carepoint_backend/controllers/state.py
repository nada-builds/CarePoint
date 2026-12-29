import calendar
from datetime import date
from flask import Blueprint, jsonify, request, session
from models.state import read_state, write_state

bp = Blueprint('state', __name__)


def one_month_ahead():
    t = date.today()
    year, month = (t.year + 1, 1) if t.month == 12 else (t.year, t.month + 1)
    return date(year, month, min(t.day, calendar.monthrange(year, month)[1]))


def check_double_booking(old, new):
    """Reject a new booking if the patient already has one at that date and time."""
    def active(items):
        return [(a.get('patientId'), a.get('date'), a.get('time'))
                for a in items if a.get('status') != 'Cancelled' and a.get('patientId')]
    before, after = active(old), active(new)
    for slot in set(after):
        if after.count(slot) > 1 and after.count(slot) > before.count(slot):
            raise ValueError('This patient already has an appointment at that time')


def patient_view(state, pid):
    """A patient only receives their own records."""
    def mine(key):
        return [x for x in state.get(key, []) if x.get('patientId') == pid]
    view = {key: ([] if isinstance(value, list) else {} if isinstance(value, dict) else value)
            for key, value in state.items()}
    view['users'] = [{k: u.get(k) for k in ('id', 'name', 'role', 'status')} | {'email': ''}
                     for u in state.get('users', [])]
    view['patients'] = [p for p in state.get('patients', []) if p.get('id') == pid]
    for key in ('invoices', 'labTests', 'meals', 'notifications'):
        view[key] = mine(key)
    # Other bookings: only the busy time, never who it is
    view['appointments'] = mine('appointments') + [
        {'date': a.get('date'), 'time': a.get('time'), 'doctor': a.get('doctor'),
         'status': a.get('status'), 'patientId': ''}
        for a in state.get('appointments', []) if a.get('patientId') != pid]
    return view


def save_patient_changes(state, sent, pid):
    """A patient may only change their own bookings, test answers, symptoms and notifications."""
    old = state.get('appointments', [])
    others = [a for a in old if a.get('patientId') != pid]
    own = [a for a in sent.get('appointments', []) if a.get('patientId') == pid]
    before = {(a.get('date'), a.get('time'), a.get('doctor')) for a in old if a.get('patientId') == pid}
    for a in own:
        key = (a.get('date'), a.get('time'), a.get('doctor'))
        if key in before or a.get('status') == 'Cancelled':
            continue
        day = date.fromisoformat(str(a.get('date')))
        if not date.today() <= day <= one_month_ahead():
            raise ValueError('Booking must be between today and 1 month ahead')
        if any((o.get('date'), o.get('time'), o.get('doctor')) == key
               and o.get('status') != 'Cancelled' for o in others):
            raise ValueError('That time is already booked')
    check_double_booking(old, others + own)
    state['appointments'] = others + own

    answers = {t.get('id'): t.get('status') for t in sent.get('labTests', [])}
    for t in state.get('labTests', []):
        if t.get('patientId') == pid and t.get('status') == 'Requested' \
                and answers.get(t.get('id')) in ('Accepted', 'Declined'):
            t['status'] = answers[t['id']]

    for p in state.get('patients', []):
        for q in sent.get('patients', []):
            if p.get('id') == pid == q.get('id') and 'symptoms' in q:
                p['symptoms'] = q['symptoms']

    notes = [n for n in state.get('notifications', []) if n.get('patientId') != pid]
    state['notifications'] = [n for n in sent.get('notifications', []) if n.get('patientId') == pid] + notes


@bp.get('/api/state')
def get_state():
    state = read_state()
    if session.get('user'):
        return jsonify({'state': state})
    if session.get('patient'):
        return jsonify({'state': patient_view(state or {}, session['patient']['id'])})
    return jsonify({'error': 'Authentication required'}), 401


@bp.put('/api/state')
def put_state():
    if not (session.get('user') or session.get('patient')):
        return jsonify({'error': 'Authentication required'}), 401
    try:
        payload = request.get_json(force=True)
        if not isinstance(payload, dict):
            raise ValueError('State must be a JSON object')
        if session.get('user'):
            check_double_booking((read_state() or {}).get('appointments', []), payload.get('appointments', []))
            write_state(payload)
        else:
            state = read_state() or {}
            save_patient_changes(state, payload, session['patient']['id'])
            write_state(state)
        return jsonify({'ok': True})
    except (ValueError, TypeError) as exc:
        return jsonify({'error': str(exc)}), 400
