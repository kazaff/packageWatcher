"""FastAPI server with recording workflow routes."""
import os
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from package_watcher.config import AppConfig, load_config
from package_watcher.db import (
    append_video,
    get_tracking,
    get_tracking_by_id,
    init_db,
    list_trackings,
    upsert_tracking,
)
from package_watcher.models import (
    CheckRequest,
    CheckResponse,
    StartRequest,
    StartResponse,
    StationInfo,
    StopRequest,
    StopResponse,
    TrackingItem,
    TrackingListResponse,
    VideoSegment,
)
from package_watcher.station_manager import StationManager

_config: AppConfig | None = None
_station_manager: StationManager | None = None
_db: sqlite3.Connection | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _config, _station_manager, _db
    config_path = os.getenv("PW_CONFIG", "config.yaml")
    _config = load_config(config_path)
    _station_manager = StationManager(_config)
    _db = init_db(_config["database_path"])
    yield
    if _station_manager:
        _station_manager.close_all()
    if _db:
        _db.close()


app = FastAPI(title="PackageWatcher", lifespan=lifespan)


def _get_db() -> sqlite3.Connection:
    if _db is None:
        raise RuntimeError("Database not initialized")
    return _db


def _get_station_manager() -> StationManager:
    if _station_manager is None:
        raise RuntimeError("StationManager not initialized")
    return _station_manager


@app.get("/api/stations", response_model=list[StationInfo])
def list_stations():
    stations = _get_station_manager().list_stations()
    return [StationInfo(**s) for s in stations]


@app.post("/api/check", response_model=CheckResponse)
def check(req: CheckRequest):
    db = _get_db()
    existing = get_tracking(db, req.tracking_no)
    if existing:
        return CheckResponse(
            status=existing["status"], tracking_no=req.tracking_no
        )
    return CheckResponse(status="new", tracking_no=req.tracking_no)


@app.post("/api/start", response_model=StartResponse)
def start(req: StartRequest):
    db = _get_db()
    sm = _get_station_manager()

    existing = get_tracking(db, req.tracking_no)
    if existing and existing["status"] == "recording":
        return StartResponse(
            status="already_recording", tracking_no=req.tracking_no
        )

    station = sm.get_station(req.station_id)
    if station.is_recording:
        raise HTTPException(
            status_code=409, detail="Station already recording"
        )

    station.start_recording(req.tracking_no)
    station.hardware.light_on()
    upsert_tracking(db, req.tracking_no, "recording")

    return StartResponse(status="recording", tracking_no=req.tracking_no)


@app.post("/api/stop", response_model=StopResponse)
def stop(req: StopRequest):
    db = _get_db()
    sm = _get_station_manager()
    station = sm.get_station(req.station_id)

    segment = station.stop_recording()
    append_video(db, req.tracking_no, segment)
    upsert_tracking(db, req.tracking_no, "done")
    station.hardware.light_off()

    return StopResponse(
        status="done",
        tracking_no=req.tracking_no,
        videos=[VideoSegment(**segment)],
    )


@app.get("/api/trackings", response_model=TrackingListResponse)
def list_trackings_route(
    q: str | None = None, page: int = 1, size: int = 20
):
    db = _get_db()
    items, total = list_trackings(
        db, q=q, page=page, size=min(size, 100)
    )
    return TrackingListResponse(
        items=[TrackingItem(**item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@app.get("/api/trackings/{tracking_id}")
def get_tracking_route(tracking_id: int):
    db = _get_db()
    item = get_tracking_by_id(db, tracking_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Tracking not found")
    return TrackingItem(**item)
