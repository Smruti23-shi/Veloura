# src/database.py
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple

DB_PATH = "data/veloura.db"


def get_connection() -> sqlite3.Connection:
    """Return a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize the database and create tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS wardrobe_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        color TEXT NOT NULL,
        style TEXT NOT NULL,
        season TEXT NOT NULL,
        occasion TEXT NOT NULL,
        formality_level TEXT NOT NULL,
        image_path TEXT,
        times_used INTEGER DEFAULT 0,
        last_used TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()


def add_wardrobe_item(
    name: str,
    category: str,
    color: str,
    style: str,
    season: str,
    occasion: str,
    formality_level: str,
    image_path: Optional[str] = None,
) -> int:
    """
    Add a new wardrobe item to the database.
    Returns the new item's ID.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO wardrobe_items
        (name, category, color, style, season, occasion, formality_level, image_path)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (name, category, color, style, season, occasion, formality_level, image_path),
    )

    item_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return item_id


def get_all_wardrobe_items() -> List[Dict[str, Any]]:
    """Return all wardrobe items as a list of dictionaries."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM wardrobe_items ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_wardrobe_item_by_id(item_id: int) -> Optional[Dict[str, Any]]:
    """Return a single wardrobe item by ID, or None if not found."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM wardrobe_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def update_wardrobe_item(
    item_id: int,
    name: Optional[str] = None,
    category: Optional[str] = None,
    color: Optional[str] = None,
    style: Optional[str] = None,
    season: Optional[str] = None,
    occasion: Optional[str] = None,
    formality_level: Optional[str] = None,
    image_path: Optional[str] = None,
) -> None:
    """Update fields of a wardrobe item. Only provided fields are updated."""
    conn = get_connection()
    cursor = conn.cursor()

    updates = []
    values: List[Any] = []

    if name is not None:
        updates.append("name = ?")
        values.append(name)
    if category is not None:
        updates.append("category = ?")
        values.append(category)
    if color is not None:
        updates.append("color = ?")
        values.append(color)
    if style is not None:
        updates.append("style = ?")
        values.append(style)
    if season is not None:
        updates.append("season = ?")
        values.append(season)
    if occasion is not None:
        updates.append("occasion = ?")
        values.append(occasion)
    if formality_level is not None:
        updates.append("formality_level = ?")
        values.append(formality_level)
    if image_path is not None:
        updates.append("image_path = ?")
        values.append(image_path)

    if not updates:
        conn.close()
        return

    values.append(item_id)
    query = f"UPDATE wardrobe_items SET {', '.join(updates)} WHERE id = ?"
    cursor.execute(query, values)

    conn.commit()
    conn.close()


def delete_wardrobe_item(item_id: int) -> None:
    """Delete a wardrobe item by ID."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM wardrobe_items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()


def increment_usage(item_id: int) -> None:
    """Increment times_used and update last_used timestamp for an item."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE wardrobe_items
        SET times_used = times_used + 1,
            last_used = ?
        WHERE id = ?
        """,
        (datetime.now(), item_id),
    )

    conn.commit()
    conn.close()


def get_items_for_recommendation(
    occasion: Optional[str] = None,
    season: Optional[str] = None,
    style: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Fetch items that match given filters for recommendation.
    If a filter is None, it is ignored.
    """
    conn = get_connection()
    cursor = conn.cursor()

    conditions = []
    values: List[Any] = []

    if occasion:
        conditions.append("occasion = ?")
        values.append(occasion)
    if season:
        conditions.append("season = ?")
        values.append(season)
    if style:
        conditions.append("style = ?")
        values.append(style)

    query = "SELECT * FROM wardrobe_items"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    cursor.execute(query, values)
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_underused_items(threshold: int = 3) -> List[Dict[str, Any]]:
    """
    Return items whose times_used is below the given threshold.
    Useful for sustainability insights.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM wardrobe_items WHERE times_used < ? ORDER BY times_used ASC",
        (threshold,),
    )
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_analytics_summary() -> Dict[str, Any]:
    """
    Return basic analytics:
    - total items
    - items by category
    - items by season
    - items by occasion
    - average usage
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Total items
    cursor.execute("SELECT COUNT(*) AS total FROM wardrobe_items")
    total = cursor.fetchone()["total"]

    # By category
    cursor.execute(
        "SELECT category, COUNT(*) AS count FROM wardrobe_items GROUP BY category"
    )
    by_category = {row["category"]: row["count"] for row in cursor.fetchall()}

    # By season
    cursor.execute(
        "SELECT season, COUNT(*) AS count FROM wardrobe_items GROUP BY season"
    )
    by_season = {row["season"]: row["count"] for row in cursor.fetchall()}

    # By occasion
    cursor.execute(
        "SELECT occasion, COUNT(*) AS count FROM wardrobe_items GROUP BY occasion"
    )
    by_occasion = {row["occasion"]: row["count"] for row in cursor.fetchall()}

    # Average usage
    cursor.execute("SELECT AVG(times_used) AS avg_usage FROM wardrobe_items")
    avg_usage = cursor.fetchone()["avg_usage"] or 0.0

    conn.close()

    return {
        "total_items": total,
        "by_category": by_category,
        "by_season": by_season,
        "by_occasion": by_occasion,
        "avg_usage": avg_usage,
    }


# Initialize DB when this module is imported (optional but convenient)
init_db()