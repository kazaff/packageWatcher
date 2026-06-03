package com.packagewatcher.app.models

data class StationInfo(
    val station_id: String,
    val camera_rtsp: String,
    val light_port: String,
    val light_channel: Int
)

data class CheckRequest(val tracking_no: String)
data class CheckResponse(val status: String, val tracking_no: String)

data class StartRequest(val station_id: String, val tracking_no: String)
data class StartResponse(val status: String, val tracking_no: String)

data class StopRequest(val station_id: String, val tracking_no: String)

data class VideoSegment(
    val file: String,
    val size: Long,
    val duration_ms: Long,
    val started_at: String,
    val stopped_at: String
)

data class StopResponse(
    val status: String,
    val tracking_no: String,
    val videos: List<VideoSegment>
)

data class TrackingItem(
    val id: Long,
    val tracking_no: String,
    val status: String,
    val videos: List<VideoSegment>,
    val created_at: String,
    val updated_at: String
)

data class TrackingListResponse(
    val items: List<TrackingItem>,
    val total: Int,
    val page: Int,
    val size: Int
)
