from __future__ import annotations
import os
import secrets
from pathlib import Path
from flask import Flask, jsonify

from models.state import init_db
from controllers import pages, state, auth

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.secret_key = os.environ.get('CAREPOINT_SECRET') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')

app.register_blueprint(pages.bp)
app.register_blueprint(state.bp)
app.register_blueprint(auth.bp)


@app.errorhandler(413)
def too_large(_):
    return jsonify({'error': 'Request too large'}), 413


init_db()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)