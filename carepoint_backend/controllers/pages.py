
from pathlib import Path
from flask import Blueprint, jsonify, send_file

bp = Blueprint('pages', __name__)
BASE_DIR = Path(__file__).resolve().parent.parent


@bp.get('/')
def home():
    return send_file(BASE_DIR / 'templates' / 'index.html')


@bp.get('/api/health')
def health():
    return jsonify({'ok': True, 'service': 'CarePoint API'})
