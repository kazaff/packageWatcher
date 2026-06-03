"""Pydantic models for API request/response."""
from pydantic import BaseModel, Field


class StationInfo(BaseModel):
    station_id: str
    camera_rtsp: str
    light_port: str
    light_channel: int


class CheckRequest(BaseModel):
    tracking_no: str = Field(..., min_length=1)


class CheckResponse(BaseModel):
    status: str  # ""new"" | ""recording"" | ""done""
    tracking_no: str


class StartRequest(BaseModel):
    station_id: str = Field(..., min_length=1)
    tracking_no: str = Field(..., min_length=1)


class StartResponse(BaseModel):
    status: str  # ""recording"" | ""exists"" | ""already_recording""
    tracking_no: str


class StopRequest(BaseModel):
    station_id: str = Field(..., min_length=1)
    tracking_no: str = Field(..., min_length=1)


class VideoSegment(BaseModel):
    file: str
    size: int
    duration_ms: int
    started_at: str
    stopped_at: str


class StopResponse(BaseModel):
    status: str
    tracking_no: str
    videos: list[VideoSegment] = []


class TrackingItem(BaseModel):
    id: int
    tracking_no: str
    status: str
    videos: list[VideoSegment]
    created_at: str
    updated_at: str


class TrackingListResponse(BaseModel):
    items: list[TrackingItem]
    total: int
    page: int
    size: int
