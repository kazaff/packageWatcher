import tempfile
from pathlib import Path
from package_watcher.db import (
    init_db,
    upsert_tracking,
    get_tracking,
    append_video,
    list_trackings,
)


def test_init_creates_table():
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_db(Path(tmp) / "test.db")
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        conn.close()
        assert any(t["name"] == "trackings" for t in tables)


def test_upsert_and_get():
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_db(Path(tmp) / "test.db")
        upsert_tracking(conn, "SF123", "new")
        t = get_tracking(conn, "SF123")
        assert t is not None
        assert t["tracking_no"] == "SF123"
        assert t["status"] == "new"
        conn.close()


def test_upsert_updates_existing():
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_db(Path(tmp) / "test.db")
        upsert_tracking(conn, "SF123", "new")
        upsert_tracking(conn, "SF123", "recording")
        t = get_tracking(conn, "SF123")
        assert t["status"] == "recording"
        conn.close()


def test_append_video():
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_db(Path(tmp) / "test.db")
        upsert_tracking(conn, "SF123", "recording")
        append_video(
            conn,
            "SF123",
            {
                "file": "output/test.mp4",
                "size": 1000,
                "duration_ms": 5000,
                "started_at": "2026-01-01T00:00:00",
                "stopped_at": "2026-01-01T00:00:05",
            },
        )
        t = get_tracking(conn, "SF123")
        assert len(t["videos"]) == 1
        assert t["videos"][0]["file"] == "output/test.mp4"
        conn.close()


def test_list_trackings_search():
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_db(Path(tmp) / "test.db")
        upsert_tracking(conn, "SF123", "done")
        upsert_tracking(conn, "YT456", "new")
        upsert_tracking(conn, "SF789", "recording")
        items, total = list_trackings(conn, q="SF")
        assert total == 2
        assert len(items) == 2
        conn.close()


def test_list_trackings_pagination():
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_db(Path(tmp) / "test.db")
        for i in range(5):
            upsert_tracking(conn, f"TEST{i}", "new")
        items, total = list_trackings(conn, page=1, size=2)
        assert total == 5
        assert len(items) == 2
        conn.close()