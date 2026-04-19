"""
База данных — SQLite для MVP (легко мигрировать на PostgreSQL).
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import Optional, List, Dict, Any

DB_PATH = os.getenv("DB_PATH", "forkies.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id     INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            age_range   TEXT,
            interests   TEXT,
            temperament TEXT,
            goal        TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            paid        INTEGER DEFAULT 0,
            group_id    INTEGER,
            restaurant  TEXT
        );

        CREATE TABLE IF NOT EXISTS groups (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            dinner_date TEXT NOT NULL,
            restaurant  TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            notified_24h INTEGER DEFAULT 0,
            notified_2h  INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS group_members (
            group_id    INTEGER,
            user_id     INTEGER,
            PRIMARY KEY (group_id, user_id),
            FOREIGN KEY (group_id) REFERENCES groups(id),
            FOREIGN KEY (user_id)  REFERENCES users(user_id)
        );
    """)
    conn.commit()
    conn.close()


def save_registration(user_id: int, data: Dict) -> None:
    conn = get_conn()
    conn.execute("""
        INSERT INTO users (user_id, name, age_range, interests, temperament, goal, paid)
        VALUES (?, ?, ?, ?, ?, ?, 1)
        ON CONFLICT(user_id) DO UPDATE SET
            name=excluded.name,
            age_range=excluded.age_range,
            interests=excluded.interests,
            temperament=excluded.temperament,
            goal=excluded.goal,
            paid=1
    """, (
        user_id,
        data.get("name"),
        data.get("age_range"),
        json.dumps(data.get("interests", []), ensure_ascii=False),
        data.get("temperament"),
        data.get("goal"),
    ))
    conn.commit()
    conn.close()


def get_user_registration(user_id: int) -> Optional[Dict]:
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE user_id = ? AND paid = 1", (user_id,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["interests"] = json.loads(d["interests"] or "[]")
    return d


def get_unmatched_users() -> List[Dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM users WHERE paid = 1 AND group_id IS NULL"
    ).fetchall()
    conn.close()
    result = []
    for row in rows:
        d = dict(row)
        d["interests"] = json.loads(d["interests"] or "[]")
        result.append(d)
    return result


def save_groups(groups: List[List[Dict]], dinner_date: str = None, restaurant: str = None) -> None:
    if not dinner_date:
        from datetime import timedelta
        today = datetime.now()
        days_ahead = 2 - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        dinner_date = (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")

    conn = get_conn()
    for group in groups:
        cur = conn.execute(
            "INSERT INTO groups (dinner_date, restaurant) VALUES (?, ?)",
            (dinner_date, restaurant)
        )
        group_id = cur.lastrowid
        for user in group:
            user_id = user.get("user_id") or user.get("id")
            conn.execute(
                "INSERT OR IGNORE INTO group_members (group_id, user_id) VALUES (?, ?)",
                (group_id, user_id)
            )
            conn.execute(
                "UPDATE users SET group_id = ? WHERE user_id = ?",
                (group_id, user_id)
            )
    conn.commit()
    conn.close()


def get_all_registrations() -> List[Dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM users WHERE paid = 1").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_groups() -> List[Dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM groups").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_group_members(group_id: int) -> List[Dict]:
    conn = get_conn()
    rows = conn.execute("""
        SELECT u.* FROM users u
        JOIN group_members gm ON gm.user_id = u.user_id
        WHERE gm.group_id = ?
    """, (group_id,)).fetchall()
    conn.close()
    result = []
    for row in rows:
        d = dict(row)
        d["interests"] = json.loads(d["interests"] or "[]")
        result.append(d)
    return result


def get_groups_needing_notification(hours_before: int) -> List[Dict]:
    from datetime import timedelta
    threshold = datetime.now() + timedelta(hours=hours_before)
    col = "notified_24h" if hours_before == 24 else "notified_2h"
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT * FROM groups
        WHERE dinner_date <= date(?)
        AND {col} = 0
        AND restaurant IS NOT NULL
    """, (threshold.strftime("%Y-%m-%d"),)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_notified(group_id: int, hours_before: int) -> None:
    col = "notified_24h" if hours_before == 24 else "notified_2h"
    conn = get_conn()
    conn.execute(f"UPDATE groups SET {col} = 1 WHERE id = ?", (group_id,))
    conn.commit()
    conn.close()


def set_restaurant(group_id: int, restaurant: str) -> None:
    conn = get_conn()
    conn.execute("UPDATE groups SET restaurant = ? WHERE id = ?", (restaurant, group_id))
    conn.execute("UPDATE users SET restaurant = ? WHERE group_id = ?", (restaurant, group_id))
    conn.commit()
    conn.close()


# Инициализируем БД при импорте
init_db()
