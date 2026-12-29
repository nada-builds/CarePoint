# Run:  python set_password.py email@example.com
import sys
from getpass import getpass
from werkzeug.security import generate_password_hash
from models.credentials import set_hash

email = sys.argv[1].strip().lower()
password = getpass("New password (at least 8 characters): ")
if len(password) < 8:
    sys.exit("Too short, nothing saved.")
set_hash(email, generate_password_hash(password))
print("Password saved for", email)
