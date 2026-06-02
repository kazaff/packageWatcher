# PackageWatcher Redesign — Android App + Python Backend

> 设计文档 · 2026-06-02 · 状态: 待实现

## 概述

从原有的 Python 离线视频分析管线，转向 **Android App + Python 后端** 的实时录制方案。

核心变化：不再事后分析视频，而是在录制时就通过手机拍照识别单号，后端控制摄像头录制并绑定单号。

## 硬件拓扑

一台后端 PC 管理多个工位，每个工位有一套独立的 USB 摄像头 + 投射灯。

`
                         ┌─────────────────────────────────────┐
                         │        Python FastAPI Server         │
                         │         (一台 PC 控制全部)            │
                         │                                      │
  Android App A ──HTTP──►│  config.yaml 预设工位:               │
  Android App B ──HTTP──►│    station-1: camera=0, light=COM3   │
  Android App C ──HTTP──►│    station-2: camera=1, light=COM4   │
                         │    station-3: camera=2, light=COM5   │
                         │                                      │
                         │  ┌──────────────────────────────┐   │
                         │  │ StationManager               │   │
                         │  │  ├─ station-1: (cam0, COM3)  │   │
                         │  │  ├─ station-2: (cam1, COM4)  │   │
                         │  │  └─ station-3: (cam2, COM5)  │   │
                         │  └──────────────────────────────┘   │
                         └──┬──────────┬──────────┬────────────┘
                            │          │          │
                     💡📹    │    💡📹  │    💡📹  │
                    station-1   station-2   station-3
`

- **Android 手机**：仅用于拍照识别条码/文字，不参与录制
- **USB 摄像头**：每工位一个，固定安装，由后端控制录制
- **投射灯**：每工位一个，后端通过串口控制开关
- **后端 PC**：运行 FastAPI 服务，连接所有摄像头和投射灯

**关键设计原则：工位纯粹是硬件路由概念。** 单号是全局唯一的业务数据，与工位无关。App 选择工位只是为了告诉后端控制哪套硬件，check/trackings 等数据查询不感知工位。

## 用户操作流程

### App 启动

1. App 调用 GET /api/stations 获取工位列表
2. 用户选择工位（持久化到本地，后续自动使用）

### 场景一：新单号 → 开始录制

1. 用户对准快递面单拍照
2. App 通过 OCR/条码识别提取单号
3. App 调用 POST /api/check → 返回 {status: "new"}
4. App 显示「开启录制」按钮
5. 用户点击 → POST /api/start {station_id, tracking_no}
6. 后端：开灯 → 启动对应工位摄像头录制 → 写入记录(status=recording)
7. App 显示「录制中...」+ 计时器

### 场景二：已有单号

- status: "done" → App 显示「重新录制」（确认后覆盖）
- status: "recording" → App 显示「停止录制」

### 停止录制

- 用户点击「停止录制」按钮，或再次扫码同一单号
- POST /api/stop {station_id, tracking_no} → 后端：停止录制 → 关灯 → 绑定视频 → status=done

## API 设计

所有接口使用 JSON，Base URL 为后端服务地址。

### GET /api/stations

返回可用工位列表。

`
响应: ["station-1", "station-2", "station-3"]
`

### POST /api/check

查询单号状态（全局，不感知工位）。

`
请求: {tracking_no: "SF1234567890"}
响应: {status: "new" | "recording" | "done", tracking_no: "SF1234567890"}
`

| status | 含义 | App 显示 |
|--------|------|----------|
| 
ew | 从未录制 | 「开启录制」 |
| ecording | 正在录制中 | 「停止录制」 |
| done | 已录制完成 | 「重新录制」 |

### POST /api/start

开始录制（需要工位 ID 来定位硬件）。

`
请求: {station_id: "station-1", tracking_no: "SF1234567890"}
响应: {status: "recording" | "exists" | "already_recording", tracking_no: "SF1234567890"}
`

该工位同一时间只能有一个单号在录制。

### POST /api/stop

停止录制（需要工位 ID 来定位硬件）。

`
请求: {station_id: "station-1", tracking_no: "SF1234567890"}
响应: {status: "done", tracking_no: "SF1234567890", videos: [...]}
`

### GET /api/trackings

单号列表（全局，支持搜索和分页）。

`
参数: q (搜索关键词, LIKE 匹配), page (默认1), size (默认20, 最大100)
响应: {items: [...], total: 42, page: 1, size: 20}
`

搜索 q 匹配单号任意位置（前缀/后缀/中间）。

### GET /api/trackings/{id}

`
响应: 单个 tracking 记录（含 videos）
`

## 数据模型 (SQLite)

仅一张表，单号全局唯一：

`sql
CREATE TABLE trackings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_no     TEXT NOT NULL UNIQUE,
    status          TEXT NOT NULL DEFAULT 'new',   -- new | recording | done
    videos          TEXT NOT NULL DEFAULT '[]',     -- JSON 数组
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE INDEX idx_tracking_no ON trackings(tracking_no);
`

ideos JSON 结构：

`json
[
  {
    "file": "output/20260602_143000_SF123456.mp4",
    "size": 52428800,
    "duration_ms": 45200,
    "started_at": "2026-06-02T14:30:00",
    "stopped_at": "2026-06-02T14:30:45"
  }
]
`

一个单号可以多次录制，每次 stop 会在 videos 数组末尾追加一条。

## 后端模块

### config.yaml

`yaml
stations:
  station-1:
    camera_index: 0
    light_port: COM3
  station-2:
    camera_index: 1
    light_port: COM4
  station-3:
    camera_index: 2
    light_port: COM5
`

### StationManager

启动时根据 config.yaml 创建所有工位实例。每个工位持有独立的 HardwareController 和 RecordingManager。

`python
class StationManager:
    def __init__(self, config: dict)
    def get_station(self, station_id: str) -> Station
    def list_stations(self) -> list[str]

class Station:
    hardware: HardwareController
    recording: RecordingManager

    def start_recording(self, tracking_no: str) -> None
    def stop_recording(self) -> VideoSegment

    @property
    def is_recording(self) -> bool
`

### HardwareController

`python
class HardwareController:
    def light_on(self) -> None   # 串口/GPIO 开灯
    def light_off(self) -> None  # 串口/GPIO 关灯
`

### RecordingManager

`python
class RecordingManager:
    def __init__(self, camera_index=0, output_dir="output/")
    def start(self, tracking_no: str) -> None    # 启动后台录制线程
    def stop(self) -> VideoSegment               # 停止录制，返回文件信息
    @property
    def is_recording(self) -> bool
`

### /api/check 内部流程

1. 查询 trackings 表 WHERE tracking_no = ?
2. 未找到 → 返回 {status: "new"}
3. 找到 → 返回对应 status

### /api/start 内部流程

1. 查询 trackings 表，若 status=done → 拒绝（需用户确认"重新录制"）
2. station = station_manager.get_station(station_id)
3. 检查 station.is_recording → 若已在录制则拒绝
4. station.hardware.light_on()
5. station.recording.start(tracking_no)
6. UPSERT trackings SET status='recording'
7. 返回 {status: "recording"}

### /api/stop 内部流程

1. station = station_manager.get_station(station_id)
2. segment = station.recording.stop()
3. station.hardware.light_off()
4. UPDATE trackings SET status='done', videos 追加 segment
5. 返回 {status: "done", videos: [...]}

## Android App

仅两个页面，功能聚焦在录制工作流：

| 页面 | 功能 |
|------|------|
| 工位选择 | App 启动时调用 GET /api/stations，用户选择工位（持久化） |
| 扫码识别 | 摄像头预览 → OCR/条码提取单号 → 调用 /api/check → 显示对应按钮 |
| 录制中 | 显示单号 + 录制计时 +「停止录制」按钮 |

**不包含**单号列表管理功能——该功能由 Web 管理端提供。

## Web 管理端（后续实现）

由 FastAPI 托管静态页面，提供：

- 单号搜索（前缀/后缀/中间匹配）
- 分页列表
- 点击单号查看视频详情

## 技术选型

| 层 | 技术 |
|----|------|
| 后端框架 | Python FastAPI |
| 视频录制 | OpenCV (cv2) |
| 数据库 | SQLite |
| 硬件控制 | pyserial / GPIO |
| Android OCR | ML Kit Text Recognition 或 PaddleOCR 移动版 |
| Android 网络 | Retrofit / OkHttp |
| Web 管理端 | 纯 HTML/JS（由 FastAPI 托管） |

## 范围与优先级

**当前轮次实现：**

1. Python 后端：FastAPI + SQLite + StationManager + HardwareController + RecordingManager
2. Android App：工位选择 + 扫码识别 + 录制控制
3. 端到端联调

**后续实现：**

- Web 管理端（单号列表 + 视频查看）
- 视频播放功能
