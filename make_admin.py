import os
import sqlite3

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "campus_portal.db")
ADMIN_EMAIL = "marikkannuselvaraj06@gmail.com"

conn = sqlite3.connect(DATABASE)

user = conn.execute(
    "SELECT id, name FROM users WHERE email = ?",
    (ADMIN_EMAIL,)
).fetchone()

if user:
    conn.execute(
        "UPDATE users SET role = 'admin' WHERE email = ?",
        (ADMIN_EMAIL,)
    )
    conn.commit()
    print("Admin account created successfully!")
    print("Name:", user[1])
    print("Email:", ADMIN_EMAIL)
else:
    print("Account not found! Please register first.")

conn.close()
