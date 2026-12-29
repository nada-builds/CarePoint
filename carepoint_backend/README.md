# CarePoint — Flask + SQLite backend prototype

This package connects the supplied CarePoint HTML/CSS/JavaScript frontend to a local Flask API and SQLite database. The existing page design and modules are retained.

## Run on macOS

1. Install Python 3 if it is not already installed: https://www.python.org/downloads/
2. Open Terminal and move into this folder (the folder containing `app.py`).
3. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install Flask:

   ```bash
   pip install -r requirements.txt
   ```

5. Start the application:

   ```bash
   python app.py
   ```

6. Open http://127.0.0.1:5000 in your browser. Keep the Terminal window open while using the app.

## Demo access

- Staff email: `admin@carepoint.com`
- Demo password: `password123`
- Patient demo login: `PT-001` and `+86 155 7035 2480`

The other seeded staff accounts use the same demo password in the original frontend.

## What is connected

- Staff login is checked through the Flask API.
- Patient ID/phone login is checked through the Flask API.
- The app's existing data collections are synchronized to SQLite through `/api/state`.
- Existing patient, appointment, invoice, inventory, staff, audit and related screens continue to use the original frontend logic.

## Important limitations

This is a local coursework/demo integration, not a production medical system. The original frontend's demo password model is retained for compatibility. The state synchronization endpoint is intentionally simple and is not a hardened authorization boundary. Do not put real patient data into it, expose it to the public internet, or deploy it for clinical use. A production version needs individual password hashes, role checks on every API endpoint, CSRF protection, encrypted transport and backups, secure medical-file storage, audit controls, and privacy/compliance review. The medical-history upload in the supplied frontend currently records the filename only; it does not upload the file to the server.

The SQLite database file (`carepoint.db`) is created automatically next to `app.py` the first time the server starts.
