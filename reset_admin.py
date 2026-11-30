import sqlite3
from werkzeug.security import generate_password_hash

NEW_PASSWORD = "Anurag5426admin$$$"      

db = sqlite3.connect("instance/foren_scan.db")
admins = db.execute("SELECT id, username FROM users WHERE role='admin'").fetchall()
print("Admin accounts:", admins)
if admins:
    uid = admins[0][0]
    db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(NEW_PASSWORD), uid))
    db.commit()
    print("Password reset for:", admins[0][1], "-> new password:", NEW_PASSWORD)