import sqlite3
import os

from config import DATABASE

os.makedirs(os.path.dirname(DATABASE), exist_ok=True)


def get_db():
    conn = sqlite3.connect(DATABASE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS flowers (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            scientific_name TEXT    DEFAULT '',
            description     TEXT    DEFAULT '',
            image_url       TEXT    DEFAULT '',
            family          TEXT    DEFAULT '',
            origin          TEXT    DEFAULT '',
            blooming_season TEXT    DEFAULT '',
            wikipedia_url   TEXT    DEFAULT '',
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_flowers_name
            ON flowers(name COLLATE NOCASE);

        CREATE TABLE IF NOT EXISTS user_uploads (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            flower_name       TEXT      NOT NULL,
            filename          TEXT      NOT NULL,
            original_filename  TEXT      NOT NULL,
            file_type         TEXT      NOT NULL CHECK(file_type IN ('image', 'video')),
            mime_type         TEXT      DEFAULT '',
            file_size         INTEGER   DEFAULT 0,
            upload_date       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            captured_at       TEXT      DEFAULT '',
            location          TEXT      DEFAULT '',
            notes             TEXT      DEFAULT '',
            flower_id         INTEGER   DEFAULT NULL,
            FOREIGN KEY (flower_id) REFERENCES flowers(id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_uploads_flower_name
            ON user_uploads(flower_name COLLATE NOCASE);

        CREATE INDEX IF NOT EXISTS idx_uploads_flower_id
            ON user_uploads(flower_id);

        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL UNIQUE,
            email         TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username
            ON users(username COLLATE NOCASE);

        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email
            ON users(email COLLATE NOCASE);
    """)

    # Migration: add user_id to user_uploads if it doesn't exist
    try:
        conn.execute("ALTER TABLE user_uploads ADD COLUMN user_id INTEGER DEFAULT NULL REFERENCES users(id) ON DELETE SET NULL")
    except sqlite3.OperationalError:
        pass

    # Migration: add name_en to flowers
    try:
        conn.execute("ALTER TABLE flowers ADD COLUMN name_en TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass

    # Migration: add flower_language
    try:
        conn.execute("ALTER TABLE flowers ADD COLUMN flower_language TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass

    # Migrations: social features
    for col, col_def in [
        ("likes_count", "INTEGER DEFAULT 0"),
        ("views_count", "INTEGER DEFAULT 0"),
    ]:
        try:
            conn.execute(f"ALTER TABLE user_uploads ADD COLUMN {col} {col_def}")
        except sqlite3.OperationalError:
            pass

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS upload_likes (
            upload_id   INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (upload_id, user_id),
            FOREIGN KEY (upload_id) REFERENCES user_uploads(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS upload_comments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            upload_id   INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            content     TEXT    NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (upload_id) REFERENCES user_uploads(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_comments_upload
            ON upload_comments(upload_id);
    """)

    conn.commit()
    conn.close()


# ── Flower queries ──

def flower_count():
    conn = get_db()
    n = conn.execute("SELECT COUNT(*) FROM flowers").fetchone()[0]
    conn.close()
    return n


def search_flowers(query, limit=24):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM flowers WHERE name LIKE ? COLLATE NOCASE ORDER BY name LIMIT ?",
        (f"%{query}%", limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_flowers(limit=24, offset=0):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM flowers ORDER BY name LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_flower(flower_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM flowers WHERE id = ?", (flower_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def insert_flower(name, scientific_name="", description="", image_url="",
                  family="", origin="", blooming_season="", wikipedia_url="",
                  name_en="", flower_language=""):
    conn = get_db()
    cur = conn.execute(
        """INSERT OR IGNORE INTO flowers
           (name, scientific_name, description, image_url, family, origin, blooming_season, wikipedia_url, name_en, flower_language)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (name, scientific_name, description, image_url, family, origin, blooming_season, wikipedia_url, name_en, flower_language),
    )
    conn.commit()
    flower_id = cur.lastrowid
    conn.close()
    return flower_id


def update_flower(flower_id, name, scientific_name="", description="", image_url="",
                  family="", origin="", blooming_season="", wikipedia_url="",
                  name_en="", flower_language="", user_id=None):
    conn = get_db()
    conn.execute(
        """UPDATE flowers SET
           name=?, scientific_name=?, description=?, image_url=?,
           family=?, origin=?, blooming_season=?, wikipedia_url=?,
           name_en=?, flower_language=?
           WHERE id=?""",
        (name, scientific_name, description, image_url, family, origin,
         blooming_season, wikipedia_url, name_en, flower_language, flower_id),
    )
    conn.commit()
    conn.close()
    return True


# ── User queries ──

def create_user(username, email, password_hash):
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        conn.commit()
        user_id = cur.lastrowid
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return None


def get_user_by_username(username):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def count_user_uploads(user_id, file_type=None):
    conn = get_db()
    sql = "SELECT COUNT(*) FROM user_uploads WHERE user_id = ?"
    params = [user_id]
    if file_type:
        sql += " AND file_type = ?"
        params.append(file_type)
    n = conn.execute(sql, params).fetchone()[0]
    conn.close()
    return n


def get_user_uploads(user_id, limit=20, offset=0, file_type=None):
    conn = get_db()
    sql = "SELECT * FROM user_uploads WHERE user_id = ?"
    params = [user_id]
    if file_type:
        sql += " AND file_type = ?"
        params.append(file_type)
    sql += " ORDER BY upload_date DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Upload queries ──

def count_uploads(file_type=None, flower_name=None, user_id=None):
    conn = get_db()
    sql = "SELECT COUNT(*) FROM user_uploads WHERE 1=1"
    params = []
    if file_type:
        sql += " AND file_type = ?"
        params.append(file_type)
    if flower_name:
        sql += " AND flower_name LIKE ? COLLATE NOCASE"
        params.append(f"%{flower_name}%")
    if user_id is not None:
        sql += " AND user_id = ?"
        params.append(user_id)
    n = conn.execute(sql, params).fetchone()[0]
    conn.close()
    return n


def get_uploads(limit=20, offset=0, file_type=None, flower_name=None, user_id=None):
    conn = get_db()
    sql = "SELECT * FROM user_uploads WHERE 1=1"
    params = []
    if file_type:
        sql += " AND file_type = ?"
        params.append(file_type)
    if flower_name:
        sql += " AND flower_name LIKE ? COLLATE NOCASE"
        params.append(f"%{flower_name}%")
    if user_id is not None:
        sql += " AND user_id = ?"
        params.append(user_id)
    sql += " ORDER BY likes_count DESC, upload_date DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_uploads_for_flower(flower_name, limit=12):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM user_uploads WHERE flower_name LIKE ? COLLATE NOCASE ORDER BY upload_date DESC LIMIT ?",
        (f"%{flower_name}%", limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def insert_upload(flower_name, filename, original_filename, file_type,
                  mime_type="", file_size=0, captured_at="", location="", notes="", flower_id=None, user_id=None):
    conn = get_db()
    conn.execute(
        """INSERT INTO user_uploads
           (flower_name, filename, original_filename, file_type, mime_type, file_size, captured_at, location, notes, flower_id, user_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (flower_name, filename, original_filename, file_type, mime_type, file_size, captured_at, location, notes, flower_id, user_id),
    )
    conn.commit()
    conn.close()


def delete_upload(upload_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM user_uploads WHERE id = ?", (upload_id,)).fetchone()
    if row:
        conn.execute("DELETE FROM user_uploads WHERE id = ?", (upload_id,))
        conn.commit()
    conn.close()
    return dict(row) if row else None


def get_upload_by_id(upload_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM user_uploads WHERE id = ?", (upload_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ── Social features ──

def toggle_like(upload_id, user_id):
    conn = get_db()
    existing = conn.execute(
        "SELECT 1 FROM upload_likes WHERE upload_id = ? AND user_id = ?",
        (upload_id, user_id),
    ).fetchone()

    if existing:
        conn.execute(
            "DELETE FROM upload_likes WHERE upload_id = ? AND user_id = ?",
            (upload_id, user_id),
        )
        conn.execute(
            "UPDATE user_uploads SET likes_count = MAX(0, likes_count - 1) WHERE id = ?",
            (upload_id,),
        )
        liked = False
    else:
        conn.execute(
            "INSERT INTO upload_likes (upload_id, user_id) VALUES (?, ?)",
            (upload_id, user_id),
        )
        conn.execute(
            "UPDATE user_uploads SET likes_count = likes_count + 1 WHERE id = ?",
            (upload_id,),
        )
        liked = True

    conn.commit()
    row = conn.execute("SELECT likes_count FROM user_uploads WHERE id = ?", (upload_id,)).fetchone()
    count = row["likes_count"] if row else 0
    conn.close()
    return {"likes_count": count, "is_liked": liked}


def get_user_likes(user_id, upload_ids):
    """Return a set of upload_ids the user has liked."""
    if not upload_ids:
        return set()
    conn = get_db()
    placeholders = ",".join("?" for _ in upload_ids)
    rows = conn.execute(
        f"SELECT upload_id FROM upload_likes WHERE user_id = ? AND upload_id IN ({placeholders})",
        [user_id] + list(upload_ids),
    ).fetchall()
    conn.close()
    return {r["upload_id"] for r in rows}


def increment_view(upload_id):
    conn = get_db()
    conn.execute(
        "UPDATE user_uploads SET views_count = views_count + 1 WHERE id = ?",
        (upload_id,),
    )
    conn.commit()
    row = conn.execute("SELECT views_count FROM user_uploads WHERE id = ?", (upload_id,)).fetchone()
    count = row["views_count"] if row else 0
    conn.close()
    return count


def add_comment(upload_id, user_id, content):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO upload_comments (upload_id, user_id, content) VALUES (?, ?, ?)",
        (upload_id, user_id, content),
    )
    conn.commit()
    comment_id = cur.lastrowid
    row = conn.execute(
        """SELECT c.*, u.username FROM upload_comments c
           JOIN users u ON c.user_id = u.id
           WHERE c.id = ?""",
        (comment_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_comments(upload_id):
    conn = get_db()
    rows = conn.execute(
        """SELECT c.*, u.username FROM upload_comments c
           JOIN users u ON c.user_id = u.id
           WHERE c.upload_id = ?
           ORDER BY c.created_at ASC""",
        (upload_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_uploads(query, limit=8):
    conn = get_db()
    rows = conn.execute(
        """SELECT * FROM user_uploads
           WHERE flower_name LIKE ? COLLATE NOCASE
           ORDER BY likes_count DESC
           LIMIT ?""",
        (f"%{query}%", limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
