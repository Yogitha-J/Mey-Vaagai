import sqlite3

def init_db():
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT,
        filepath TEXT,
        extracted_text TEXT,
        summary TEXT,
        translated_summary TEXT,
        status TEXT DEFAULT 'Pending',
        hearing_date TEXT,
        hearing_location TEXT,
        hearing_notes TEXT,
        created_at DATE DEFAULT (DATE('now'))

    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS chat (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER,
        question TEXT,
        answer TEXT,
        created_at DATE DEFAULT (DATE('now'))
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS escalation (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER,
        citizen_email TEXT,
        reason TEXT,
        created_at DATE DEFAULT (DATE('now'))

    )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized!")
