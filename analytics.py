"""
Smart QR Pro - Analytics & Reporting Engine
===========================================
Calculates accurate application metrics, static vs dynamic breakdowns,
daily/monthly click trends, and popular dynamic links.
Includes CSV export functionality.
"""

from typing import Dict, Any, List
from database import get_db_connection


def get_dashboard_metrics(db_path: str = None) -> Dict[str, Any]:
    """
    Computes summary metrics for the main dashboard cards:
    - Total QR codes created
    - Static vs Dynamic QR counts
    - Total dynamic redirect clicks tracked
    - Total scans logged via scanner
    - Total favorites
    """
    conn = get_db_connection(db_path)
    try:
        # Total generated QRs
        row_total = conn.execute("SELECT COUNT(*) AS total FROM qr_records;").fetchone()
        total_qrs = row_total["total"] if row_total else 0

        # Dynamic QRs count
        row_dyn = conn.execute("SELECT COUNT(*) AS total FROM qr_records WHERE is_dynamic = 1;").fetchone()
        dynamic_qrs = row_dyn["total"] if row_dyn else 0
        static_qrs = total_qrs - dynamic_qrs

        # Total dynamic clicks tracked
        row_clicks = conn.execute("SELECT SUM(total_clicks) AS total FROM dynamic_links;").fetchone()
        total_clicks = row_clicks["total"] or 0 if row_clicks else 0

        # Total scans logged
        row_scans = conn.execute("SELECT COUNT(*) AS total FROM scan_history;").fetchone()
        total_scans = row_scans["total"] if row_scans else 0

        # Total favorites
        row_favs = conn.execute("SELECT COUNT(*) AS total FROM qr_records WHERE is_favorite = 1;").fetchone()
        total_favs = row_favs["total"] if row_favs else 0

        return {
            "total_qrs": total_qrs,
            "static_qrs": static_qrs,
            "dynamic_qrs": dynamic_qrs,
            "total_clicks": total_clicks,
            "total_scans": total_scans,
            "total_favs": total_favs,
        }
    finally:
        conn.close()


def get_daily_click_trend(days: int = 14, db_path: str = None) -> Dict[str, List[Any]]:
    """
    Retrieves dynamic link clicks grouped by date for the last N days.
    Returns labels (dates) and data points (counts) formatted for Chart.js.
    """
    conn = get_db_connection(db_path)
    try:
        # SQLite date function: date(clicked_at)
        sql = """
            SELECT date(clicked_at) AS click_date, COUNT(*) AS count
            FROM dynamic_analytics
            WHERE clicked_at >= date('now', ?)
            GROUP BY date(clicked_at)
            ORDER BY click_date ASC;
        """
        rows = conn.execute(sql, (f"-{days} days",)).fetchall()

        labels = [row["click_date"] for row in rows]
        counts = [row["count"] for row in rows]

        return {
            "labels": labels,
            "data": counts
        }
    finally:
        conn.close()


def get_category_distribution(db_path: str = None) -> Dict[str, List[Any]]:
    """
    Returns counts of QR codes grouped by category for donut/pie charts.
    """
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute("""
            SELECT category, COUNT(*) AS count
            FROM qr_records
            GROUP BY category
            ORDER BY count DESC;
        """).fetchall()

        labels = [row["category"] for row in rows]
        counts = [row["count"] for row in rows]

        return {
            "labels": labels,
            "data": counts
        }
    finally:
        conn.close()


def get_qr_type_distribution(db_path: str = None) -> Dict[str, List[Any]]:
    """
    Returns counts of QR codes grouped by QR content type (url, wifi, vcard, etc.).
    """
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute("""
            SELECT qr_type, COUNT(*) AS count
            FROM qr_records
            GROUP BY qr_type
            ORDER BY count DESC;
        """).fetchall()

        labels = [row["qr_type"].replace("_", " ").title() for row in rows]
        counts = [row["count"] for row in rows]

        return {
            "labels": labels,
            "data": counts
        }
    finally:
        conn.close()


def get_top_dynamic_links(limit: int = 5, db_path: str = None) -> List[Dict[str, Any]]:
    """
    Returns the top most visited dynamic links with their click counts.
    """
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute("""
            SELECT short_code, title, target_url, total_clicks, is_active, created_at
            FROM dynamic_links
            ORDER BY total_clicks DESC, created_at DESC
            LIMIT ?;
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_full_analytics_payload(db_path: str = None) -> Dict[str, Any]:
    """
    Packages all analytics datasets into a single JSON-serializable dictionary.
    """
    return {
        "metrics": get_dashboard_metrics(db_path),
        "daily_clicks": get_daily_click_trend(14, db_path),
        "category_dist": get_category_distribution(db_path),
        "type_dist": get_qr_type_distribution(db_path),
        "top_links": get_top_dynamic_links(5, db_path),
    }
