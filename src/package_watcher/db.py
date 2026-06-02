"""SQLite database for tracking numbers and video metadata."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def init_db(db_path: str | Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trackings (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            tracking_no     TEXT NOT NULL UNIQUE,
            status          TEXT NOT NULL DEFAULT 'new',
            videos          TEXT NOT NULL DEFAULT '[]',
            created_at      TEXT NOT NULL,
            updated_at      TEXT NOT NULL
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_tracking_no ON trackings(tracking_no)"
    )
    conn.commit()
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_tracking(
    conn: sqlite3.Connection, tracking_no: str, status: str
) -> dict[str, Any]:
    now = _now()
    conn.execute(
        """INSERT INTO trackings (tracking_no, status, created_at, updated_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(tracking_no) DO UPDATE SET
               status = excluded.status,
               updated_at = excluded.updated_at""",
        (tracking_no, status, now, now),
    )
    conn.commit()
    return get_tracking(conn, tracking_no) or {}


def get_tracking(
    conn: sqlite3.Connection, tracking_no: str
) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM trackings WHERE tracking_no = ?", (tracking_no,)
    ).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def append_video(
    conn: sqlite3.Connection, tracking_no: str, video: dict[str, Any]
) -> None:
    row = conn.execute(
        "SELECT videos FROM trackings WHERE tracking_no = ?", (tracking_no,)
    ).fetchone()
    if row is None:
        return
    videos = json.loads(row["videos"])
    videos.append(video)
    conn.execute(
        "UPDATE trackings SET videos = ?, updated_at = ? WHERE tracking_no = ?",
        (json.dumps(videos), _now(), tracking_no),
    )
    conn.commit()


def list_trackings(
    conn: sqlite3.Connection,
    q: str | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[dict[str, Any]], int]:
    if q:
        where = "WHERE tracking_no LIKE ?"
        params: tuple = (f"%{q}%",)
    else:
        where = ""
        params = ()

    total_row = conn.execute(
        f"SELECT COUNT(*) as cnt FROM trackings {where}", params
    ).fetchone()
    total = total_row["cnt"] if total_row else 0

    offset = (page - 1) * size
    rows = conn.execute(
        f"SELECT * FROM trackings {where} ORDER BY updated_at DESC LIMIT ? OFFSET ?",
        params + (size, offset),
    ).fetchall()
    return [_row_to_dict(r) for r in rows], total


def get_tracking_by_id(
    conn: sqlite3.Connection, tracking_id: int
) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM trackings WHERE id = ?", (tracking_id,)
    ).fetchone()
    return _row_to_dict(row) if row else None


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "tracking_no": row["tracking_no"],
        "status": row["status"],
        "videos": json.loads(row["videos"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }