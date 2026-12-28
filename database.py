import os
import sqlite3


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "campus_portal.db")


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_database():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            location TEXT,
            item_type TEXT,
            image TEXT,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER,
            user_id INTEGER,
            message TEXT,
            status TEXT DEFAULT 'Pending'
        )
    """)

    columns = conn.execute("PRAGMA table_info(users)").fetchall()
    column_names = [column["name"] for column in columns]

    if "role" not in column_names:
        conn.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'student'")
    if "account_status" not in column_names:
        conn.execute("ALTER TABLE users ADD COLUMN account_status TEXT DEFAULT 'Active'")
    if "points" not in column_names:
        conn.execute("ALTER TABLE users ADD COLUMN points INTEGER DEFAULT 0")

    new_columns = {
        "designation": "TEXT DEFAULT 'Student'",
        "department": "TEXT",
        "study_year": "TEXT",
        "register_number": "TEXT",
        "employee_id": "TEXT",
        "identity_details": "TEXT",
    }
    for column_name, column_type in new_columns.items():
        if column_name not in column_names:
            conn.execute(
                f"ALTER TABLE users ADD COLUMN {column_name} {column_type}"
            )

    claim_columns = [
        column["name"]
        for column in conn.execute("PRAGMA table_info(claims)").fetchall()
    ]
    if "verification_details" not in claim_columns:
        conn.execute("ALTER TABLE claims ADD COLUMN verification_details TEXT")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_id INTEGER,
            points INTEGER NOT NULL,
            reason TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, item_id, reason)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS resource_listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            resource_condition TEXT,
            sharing_type TEXT NOT NULL,
            exchange_want TEXT,
            status TEXT DEFAULT 'Available',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS resource_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            requester_id INTEGER NOT NULL,
            message TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS skill_offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill_name TEXT NOT NULL,
            description TEXT,
            mode TEXT DEFAULT 'Online',
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS skill_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            offer_id INTEGER NOT NULL,
            requester_id INTEGER NOT NULL,
            message TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            item_id INTEGER,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    notification_columns = [
        column["name"]
        for column in conn.execute(
            "PRAGMA table_info(notifications)"
        ).fetchall()
    ]
    if "sender_id" not in notification_columns:
        conn.execute("ALTER TABLE notifications ADD COLUMN sender_id INTEGER")

    conn.commit()
    conn.close()

