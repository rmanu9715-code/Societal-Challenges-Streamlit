import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = Path(__file__).parent / "civicbridge.db"

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Student', organisation TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            category TEXT NOT NULL, location TEXT, urgency TEXT NOT NULL,
            description TEXT NOT NULL, impact TEXT, user_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL, body TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(issue_id) REFERENCES issues(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS votes (
            issue_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(issue_id,user_id),
            FOREIGN KEY(issue_id) REFERENCES issues(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        """)

def create_user(name, email, password, role="Student", organisation=""):
    try:
        with connect() as con:
            con.execute("INSERT INTO users(name,email,password_hash,role,organisation) VALUES(?,?,?,?,?)",
                        (name,email,generate_password_hash(password),role,organisation))
        return True, "Created"
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."

def authenticate(email, password):
    with connect() as con:
        row = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if row and check_password_hash(row["password_hash"], password):
        return dict(row)
    return None

def get_user_by_email(email):
    with connect() as con:
        row = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    return dict(row) if row else None

def create_issue(title, category, location, urgency, description, impact, user_id):
    with connect() as con:
        cur = con.execute("""INSERT INTO issues(title,category,location,urgency,description,impact,user_id)
                           VALUES(?,?,?,?,?,?,?)""", (title,category,location,urgency,description,impact,user_id))
        return cur.lastrowid

def list_issues(limit=None):
    query = """SELECT i.*, u.name AS reporter,
               (SELECT COUNT(*) FROM votes v WHERE v.issue_id=i.id) AS votes
               FROM issues i JOIN users u ON u.id=i.user_id ORDER BY i.created_at DESC"""
    if limit: query += " LIMIT ?"
    with connect() as con:
        rows = con.execute(query, (limit,) if limit else ()).fetchall()
    return [dict(r) for r in rows]

def get_issue(issue_id):
    with connect() as con:
        row = con.execute("""SELECT i.*,u.name AS reporter,
          (SELECT COUNT(*) FROM votes v WHERE v.issue_id=i.id) AS votes
          FROM issues i JOIN users u ON u.id=i.user_id WHERE i.id=?""", (issue_id,)).fetchone()
    return dict(row) if row else None

def add_comment(issue_id, user_id, body):
    with connect() as con:
        con.execute("INSERT INTO comments(issue_id,user_id,body) VALUES(?,?,?)", (issue_id,user_id,body))

def get_comments(issue_id):
    with connect() as con:
        rows = con.execute("""SELECT c.*,u.name AS author FROM comments c
          JOIN users u ON u.id=c.user_id WHERE c.issue_id=? ORDER BY c.created_at""", (issue_id,)).fetchall()
    return [dict(r) for r in rows]

def vote_issue(issue_id, user_id):
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO votes(issue_id,user_id) VALUES(?,?)", (issue_id,user_id))

def has_voted(issue_id, user_id):
    with connect() as con:
        return con.execute("SELECT 1 FROM votes WHERE issue_id=? AND user_id=?", (issue_id,user_id)).fetchone() is not None

def update_issue_status(issue_id, status):
    with connect() as con:
        con.execute("UPDATE issues SET status=? WHERE id=?", (status,issue_id))

def get_dashboard_stats():
    with connect() as con:
        total = con.execute("SELECT COUNT(*) FROM issues").fetchone()[0]
        opened = con.execute("SELECT COUNT(*) FROM issues WHERE status IN ('Open','In progress')").fetchone()[0]
        comments = con.execute("SELECT COUNT(*) FROM comments").fetchone()[0]
        users = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    return {"total":total,"open":opened,"comments":comments,"users":users}

def promote_admin(email):
    with connect() as con:
        cur = con.execute("UPDATE users SET role='Admin' WHERE email=?", (email.lower(),))
        return cur.rowcount
