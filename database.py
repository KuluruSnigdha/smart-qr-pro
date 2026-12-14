"""
Smart QR Pro - SQLite Database Manager
======================================
Handles all database operations using Python's built-in sqlite3 module.
Ensures persistent storage, parameterized queries, and ACID transactions.
"""

import os
import sqlite3
import csv
import io
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple

# Default database location relative to project root (uses /tmp on read-only serverless hosts)
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_IS_SERVERLESS = bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")) or not os.access(_BASE_DIR, os.W_OK)
DEFAULT_DB_PATH = "/tmp/smart_qr.db" if _IS_SERVERLESS else os.path.join(_BASE_DIR, "smart_qr.db")


def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """
    Creates and returns a connection to the SQLite database.
    Configures row factory to return dictionary-like sqlite3.Row objects.
    """
    path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    # Enable foreign key constraint support and fast memory temp store
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA temp_store = MEMORY;")
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    """
    Initializes database schema and populates initial default categories.
    Idempotent: Uses CREATE TABLE IF NOT EXISTS.
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
    except Exception:
        pass

    try:
        # 1. Categories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                color TEXT DEFAULT '#4F46E5',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # 2. QR Records table (Static & Dynamic definitions)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS qr_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT DEFAULT 'General',
                qr_type TEXT NOT NULL,
                raw_content TEXT NOT NULL,
                qr_image_path TEXT NOT NULL,
                foreground_color TEXT DEFAULT '#000000',
                background_color TEXT DEFAULT '#FFFFFF',
                size INTEGER DEFAULT 10,
                error_correction TEXT DEFAULT 'M',
                has_logo INTEGER DEFAULT 0,
                is_dynamic INTEGER DEFAULT 0,
                dynamic_code TEXT,
                is_favorite INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # 3. Dynamic QR Links & Redirection state
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                target_url TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                expires_at TIMESTAMP NULL,
                total_clicks INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # 4. Dynamic Analytics - Clicks & Visits
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dynamic_code TEXT NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                referrer TEXT,
                clicked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (dynamic_code) REFERENCES dynamic_links(short_code) ON DELETE CASCADE
            );
        """)

        # 5. Scan History (Decoded uploads and live camera scans)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                qr_content TEXT NOT NULL,
                content_type TEXT NOT NULL,
                source TEXT DEFAULT 'upload',
                is_safe INTEGER DEFAULT 1,
                notes TEXT DEFAULT '',
                scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # 6. Insert default categories if table is empty
        default_categories = [
            ("General", "#6B7280"),
            ("Business", "#3B82F6"),
            ("Personal", "#10B981"),
            ("Marketing", "#F59E0B"),
            ("Payments", "#8B5CF6"),
            ("Social Media", "#EC4899"),
        ]

        for cat_name, cat_color in default_categories:
            cursor.execute(
                "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?);",
                (cat_name, cat_color)
            )

        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Categories CRUD
# ---------------------------------------------------------------------------

def get_categories(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns list of all categories."""
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM categories ORDER BY name ASC;").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def add_category(name: str, color: str = "#4F46E5", db_path: Optional[str] = None) -> bool:
    """Adds a new category name and color theme."""
    conn = get_db_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO categories (name, color) VALUES (?, ?);",
            (name.strip(), color.strip())
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# QR Records CRUD
# ---------------------------------------------------------------------------

def insert_qr_record(record: Dict[str, Any], db_path: Optional[str] = None) -> int:
    """
    Inserts a newly generated QR record into the database.
    Returns the newly generated primary key id.
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
    except Exception:
        pass
    try:
        cursor.execute("""
            INSERT INTO qr_records (
                name, category, qr_type, raw_content, qr_image_path,
                foreground_color, background_color, size, error_correction,
                has_logo, is_dynamic, dynamic_code, is_favorite
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            record.get("name", "Untitled QR"),
            record.get("category", "General"),
            record.get("qr_type", "text"),
            record.get("raw_content", ""),
            record.get("qr_image_path", ""),
            record.get("foreground_color", "#000000"),
            record.get("background_color", "#FFFFFF"),
            record.get("size", 10),
            record.get("error_correction", "M"),
            1 if record.get("has_logo") else 0,
            1 if record.get("is_dynamic") else 0,
            record.get("dynamic_code"),
            1 if record.get("is_favorite") else 0
        ))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_qr_records(
    search: Optional[str] = None,
    category: Optional[str] = None,
    qr_type: Optional[str] = None,
    is_favorite: Optional[bool] = None,
    is_dynamic: Optional[bool] = None,
    sort_by: str = "created_at",
    sort_order: str = "DESC",
    db_path: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Retrieves saved QR records with flexible filtering and sorting.
    """
    conn = get_db_connection(db_path)
    query = "SELECT * FROM qr_records WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR raw_content LIKE ?)"
        term = f"%{search.strip()}%"
        params.extend([term, term])

    if category and category != "All":
        query += " AND category = ?"
        params.append(category)

    if qr_type and qr_type != "All":
        query += " AND qr_type = ?"
        params.append(qr_type)

    if is_favorite is not None:
        query += " AND is_favorite = ?"
        params.append(1 if is_favorite else 0)

    if is_dynamic is not None:
        query += " AND is_dynamic = ?"
        params.append(1 if is_dynamic else 0)

    # Allowed sorting columns for SQL safety
    allowed_cols = {"created_at", "name", "category", "size", "qr_type"}
    col = sort_by if sort_by in allowed_cols else "created_at"
    order = "ASC" if sort_order.upper() == "ASC" else "DESC"

    query += f" ORDER BY {col} {order};"

    try:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_qr_record_by_id(record_id: int, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Fetches a single QR record by its primary key ID."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM qr_records WHERE id = ?;", (record_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_qr_record(record_id: int, updates: Dict[str, Any], db_path: Optional[str] = None) -> bool:
    """Updates fields of an existing QR record."""
    allowed_fields = {"name", "category", "is_favorite"}
    set_clauses = []
    params = []

    for key, val in updates.items():
        if key in allowed_fields:
            set_clauses.append(f"{key} = ?")
            params.append(val)

    if not set_clauses:
        return False

    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
    params.append(record_id)

    conn = get_db_connection(db_path)
    try:
        sql = f"UPDATE qr_records SET {', '.join(set_clauses)} WHERE id = ?;"
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def toggle_favorite(record_id: int, db_path: Optional[str] = None) -> bool:
    """Toggles the is_favorite boolean status of a QR record."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE qr_records SET is_favorite = (1 - is_favorite) WHERE id = ?;", (record_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def delete_qr_record(record_id: int, db_path: Optional[str] = None) -> Optional[str]:
    """
    Deletes a QR record from the database.
    Returns the file path of the image if found, allowing caller to clean up file.
    """
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        row = cursor.execute("SELECT qr_image_path, dynamic_code FROM qr_records WHERE id = ?;", (record_id,)).fetchone()
        if not row:
            return None

        image_path = row["qr_image_path"]
        dynamic_code = row["dynamic_code"]

        cursor.execute("DELETE FROM qr_records WHERE id = ?;", (record_id,))
        if dynamic_code:
            cursor.execute("DELETE FROM dynamic_links WHERE short_code = ?;", (dynamic_code,))
            cursor.execute("DELETE FROM dynamic_analytics WHERE dynamic_code = ?;", (dynamic_code,))

        conn.commit()
        return image_path
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Dynamic QR Code Management
# ---------------------------------------------------------------------------

def create_dynamic_link(
    short_code: str,
    title: str,
    target_url: str,
    expires_at: Optional[str] = None,
    db_path: Optional[str] = None
) -> int:
    """Creates a new dynamic link redirect entry."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
    except Exception:
        pass
    try:
        cursor.execute("""
            INSERT INTO dynamic_links (short_code, title, target_url, expires_at)
            VALUES (?, ?, ?, ?);
        """, (short_code, title, target_url, expires_at))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_dynamic_link(short_code: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieves dynamic link metadata by short_code."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM dynamic_links WHERE short_code = ?;", (short_code,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_all_dynamic_links(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns all dynamic links with click metrics."""
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute("""
            SELECT d.*, q.qr_image_path, q.id AS qr_record_id
            FROM dynamic_links d
            LEFT JOIN qr_records q ON d.short_code = q.dynamic_code
            ORDER BY d.created_at DESC;
        """).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def update_dynamic_link(
    short_code: str,
    target_url: Optional[str] = None,
    is_active: Optional[int] = None,
    expires_at: Optional[str] = None,
    title: Optional[str] = None,
    db_path: Optional[str] = None
) -> bool:
    """Updates target destination URL, active status, or expiry date of dynamic QR."""
    set_clauses = []
    params = []

    if target_url is not None:
        set_clauses.append("target_url = ?")
        params.append(target_url)
    if is_active is not None:
        set_clauses.append("is_active = ?")
        params.append(is_active)
    if expires_at is not None:
        set_clauses.append("expires_at = ?")
        params.append(expires_at if expires_at != "" else None)
    if title is not None:
        set_clauses.append("title = ?")
        params.append(title)

    if not set_clauses:
        return False

    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
    params.append(short_code)

    conn = get_db_connection(db_path)
    try:
        sql = f"UPDATE dynamic_links SET {', '.join(set_clauses)} WHERE short_code = ?;"
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def record_dynamic_click(
    short_code: str,
    ip_address: str = "",
    user_agent: str = "",
    referrer: str = "",
    db_path: Optional[str] = None
) -> None:
    """Logs a redirect visit and increments the dynamic link total click counter."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
    except Exception:
        pass
    try:
        # Insert analytics entry
        cursor.execute("""
            INSERT INTO dynamic_analytics (dynamic_code, ip_address, user_agent, referrer)
            VALUES (?, ?, ?, ?);
        """, (short_code, ip_address, user_agent, referrer))

        # Increment total clicks count
        cursor.execute("""
            UPDATE dynamic_links
            SET total_clicks = total_clicks + 1
            WHERE short_code = ?;
        """, (short_code,))

        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Scan History CRUD
# ---------------------------------------------------------------------------

def insert_scan_history(
    qr_content: str,
    content_type: str,
    source: str = "upload",
    is_safe: int = 1,
    notes: str = "",
    db_path: Optional[str] = None
) -> int:
    """Inserts a decoded scan into history."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
    except Exception:
        pass
    try:
        cursor.execute("""
            INSERT INTO scan_history (qr_content, content_type, source, is_safe, notes)
            VALUES (?, ?, ?, ?, ?);
        """, (qr_content, content_type, source, is_safe, notes))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_scan_history(limit: int = 50, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieves recent decoded scan events."""
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute("""
            SELECT * FROM scan_history
            ORDER BY scanned_at DESC
            LIMIT ?;
        """, (limit,)).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def clear_scan_history(scan_id: Optional[int] = None, db_path: Optional[str] = None) -> bool:
    """Clears a specific scan or all scan history entries."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        if scan_id:
            cursor.execute("DELETE FROM scan_history WHERE id = ?;", (scan_id,))
        else:
            cursor.execute("DELETE FROM scan_history;")
        conn.commit()
        return True
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CSV Export Utilities
# ---------------------------------------------------------------------------

def export_qr_records_to_csv(db_path: Optional[str] = None) -> str:
    """Exports all saved QR records into a CSV formatted string."""
    records = get_qr_records(db_path=db_path)
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "ID", "Name", "Category", "QR Type", "Content",
        "Foreground", "Background", "Size", "Error Correction",
        "Is Dynamic", "Dynamic Code", "Is Favorite", "Created At"
    ])

    for r in records:
        writer.writerow([
            r["id"], r["name"], r["category"], r["qr_type"], r["raw_content"],
            r["foreground_color"], r["background_color"], r["size"], r["error_correction"],
            "Yes" if r["is_dynamic"] else "No", r["dynamic_code"] or "",
            "Yes" if r["is_favorite"] else "No", r["created_at"]
        ])

    return output.getvalue()


def export_dynamic_analytics_to_csv(db_path: Optional[str] = None) -> str:
    """Exports all dynamic redirect click analytics into a CSV formatted string."""
    conn = get_db_connection(db_path)
    output = io.StringIO()
    writer = csv.writer(output)

    try:
        rows = conn.execute("""
            SELECT a.id, a.dynamic_code, d.title, d.target_url,
                   a.ip_address, a.user_agent, a.referrer, a.clicked_at
            FROM dynamic_analytics a
            JOIN dynamic_links d ON a.dynamic_code = d.short_code
            ORDER BY a.clicked_at DESC;
        """).fetchall()

        writer.writerow([
            "Click ID", "Short Code", "Link Title", "Target URL",
            "IP Address", "User Agent", "Referrer", "Timestamp"
        ])

        for row in rows:
            writer.writerow([
                row["id"], row["dynamic_code"], row["title"], row["target_url"],
                row["ip_address"], row["user_agent"], row["referrer"], row["clicked_at"]
            ])

        return output.getvalue()
    finally:
        conn.close()


def find_duplicate_qr(raw_content: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Checks if a QR record with identical payload already exists in SQLite."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            "SELECT id, name, qr_type, created_at, qr_image_path FROM qr_records WHERE raw_content = ? LIMIT 1;",
            ((raw_content or "").strip(),)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_qr_summary_metrics(db_path: Optional[str] = None) -> Dict[str, Any]:
    """Calculates factual overview metrics based on real SQLite database entries."""
    conn = get_db_connection(db_path)
    try:
        total_qrs = conn.execute("SELECT COUNT(*) FROM qr_records;").fetchone()[0]
        recent_24h = conn.execute(
            "SELECT COUNT(*) FROM qr_records WHERE created_at >= datetime('now', '-1 day');"
        ).fetchone()[0]

        rows = conn.execute(
            "SELECT qr_type, COUNT(*) as cnt FROM qr_records GROUP BY qr_type ORDER BY cnt DESC;"
        ).fetchall()
        type_counts = {r["qr_type"]: r["cnt"] for r in rows}
        top_type = rows[0]["qr_type"] if rows else "None"
        top_type_pct = round((rows[0]["cnt"] / total_qrs * 100), 1) if (rows and total_qrs > 0) else 0

        total_scans = conn.execute("SELECT COUNT(*) FROM scan_history;").fetchone()[0]

        return {
            "total_qrs": total_qrs,
            "recent_24h": recent_24h,
            "most_common_type": top_type,
            "most_common_type_pct": top_type_pct,
            "type_counts": type_counts,
            "total_scans_logged": total_scans
        }
    finally:
        conn.close()
