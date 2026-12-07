"""Create or promote an admin user with a real password hash."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from werkzeug.security import generate_password_hash
from app.database import fetch_one, execute

EMAIL    = sys.argv[1] if len(sys.argv) > 1 else "admin@carboniq.com"
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "admin123"
NAME     = sys.argv[3] if len(sys.argv) > 3 else "CarbonIQ Admin"

pw_hash = generate_password_hash(PASSWORD)

row = fetch_one("SELECT id FROM users WHERE email = %s", (EMAIL,))
if row:
    execute(
        "UPDATE users SET password_hash=%s, role='admin', active=TRUE WHERE email=%s",
        (pw_hash, EMAIL),
    )
    print(f"[ok] updated admin {EMAIL}")
else:
    execute(
        "INSERT INTO users (name, email, password_hash, role, active) "
        "VALUES (%s, %s, %s, 'admin', TRUE)",
        (NAME, EMAIL, pw_hash),
    )
    print(f"[ok] created admin {EMAIL}")
