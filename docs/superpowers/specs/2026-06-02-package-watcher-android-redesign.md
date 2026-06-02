# PackageWatcher Redesign — Android App + Python Backend

> 设计文档 · 2026-06-02 · 状态: 待实现

## 概述

从原有的 Python 离线视频分析管线，转向 **Android App + Python 后端** 的实时录制方案。

核心变化：不再事后分析视频，而是在录制时就通过手机拍照识别单号，后端控制摄像头录制并绑定单号。

## 硬件拓扑

一台后端 PC 管理多个工位，每个工位有一套独立的摄像头 + 投射灯。

```
                         ┌─────────────────────────────────────┐
                         │        Python FastAPI Server         │
                         │         (一台 PC 控制全部)            │
                         │                                      │
  Android App A ──HTTP──►│  摄像头: RTSP 网络摄像头              │
  Android App B ──HTTP──►│  投射灯: USB 继电器 → 220V LED 射灯  │
  Android App C ──HTTP──►│                                      │
                         │  ┌──────────────────────────────┐   │
                         │  │ StationManager               │   │
                         │  │  ├─ station-1                │   │
                         │  │  ├─ station-2                │   │
                         │  │  └─ station-3                │   │
                         │  └──────────────────────────────┘   │
                         └──┬──────────┬──────────┬────────────┘
                            │          │          │
                     💡📹    │    💡📹  │    💡📹  │
                    station-1   station-2   station-3
```

- **Android 手机**：仅用于拍照识别条码/文字，不参与录制
- **摄像头**：RTSP 网络摄像头，每工位一个，通过局域网连接后端 PC
- **投射灯**：220V LED 射灯，通过 USB 继电器模块控制开关
  - 一个多路 USB 继电器模块插在后端 PC USB 口，识别为 COM 口
  - 每路灯串联在继电器的常开触点上（火线通断）
  - 所有工位共用一个继电器模块，靠通道号区分
  - **灯作为录制状态指示灯**：先启动录制，成功后亮灯；停止时先关灯，再停止录制

**关键设计原则：工位纯粹是硬件路由概念。** 单号是全局唯一的业务数据，与工位无关。App 选择工位只是为了告诉后端控制哪套硬件，check/trackings 等数据查询不感知工位。

## 用户操作流程

### App 启动（每次）

1. App 调用 GET /api/stations 获取工位列表
2. 用户选择工位（不持久化，每次启动都选）

### 场景一：新单号 → 开始录制

1. 用户对准快递面单拍照
2. App 通过 OCR/条码识别提取单号
3. App 调用 POST /api/check → 返回 {status: "new"}
4. App 显示「开启录制」按钮
5. 用户点击 → POST /api/start {station_id, tracking_no}
6. 后端：连接 RTSP → 启动录制 → **亮灯**（录制正常开启的信号）
7. App 显示「录制中...」+ 计时器

### 场景二：已有单号

- status: "done" → App 显示「重新录制」（确认后覆盖）
- status: "recording" → App 显示「停止录制」

### 停止录制

- 用户点击「停止录制」按钮，或再次扫码同一单号
- POST /api/stop {station_id, tracking_no}
- 后端：停止录制 → 绑定视频 → **关灯** → status=done

## API 设计

所有接口使用 JSON，Base URL 为后端服务地址。

### GET /api/stations

返回可用工位列表。

```
响应: ["station-1", "station-2", "station-3"]
```

### POST /api/check

查询单号状态（全局，不感知工位）。

```
请求: {tracking_no: "SF1234567890"}
响应: {status: "new" | "recording" | "done", tracking_no: "SF1234567890"}
```

| status | 含义 | App 显示 |
|--------|------|----------|
| `new` | 从未录制 | 「开启录制」 |
| `recording` | 正在录制中 | 「停止录制」 |
| `done` | 已录制完成 | 「重新录制」 |

### POST /api/start

开始录制（需要工位 ID 来定位硬件）。

```
请求: {station_id: "station-1", tracking_no: "SF1234567890"}
响应: {status: "recording" | "exists" | "already_recording", tracking_no: "SF1234567890"}
```

该工位同一时间只能有一个单号在录制。

### POST /api/stop

停止录制（需要工位 ID 来定位硬件）。

```
请求: {station_id: "station-1", tracking_no: "SF1234567890"}
响应: {status: "done", tracking_no: "SF1234567890", videos: [...]}
```

### GET /api/trackings

单号列表（全局，支持搜索和分页）。

```
参数: q (搜索关键词, LIKE 匹配), page (默认1), size (默认20, 最大100)
响应: {items: [...], total: 42, page: 1, size: 20}
```

搜索 q 匹配单号任意位置（前缀/后缀/中间）。

### GET /api/trackings/{id}

```
响应: 单个 tracking 记录（含 videos）
```

## 数据模型 (SQLite)

仅一张表，单号全局唯一：

```sql
CREATE TABLE trackings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_no     TEXT NOT NULL UNIQUE,
    status          TEXT NOT NULL DEFAULT 'new',   -- new | recording | done
    videos          TEXT NOT NULL DEFAULT '[]',     -- JSON 数组
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE INDEX idx_tracking_no ON trackings(tracking_no);
```

videos JSON 结构：

```json
[
  {
    "file": "output/20260602_143000_SF123456.mp4",
    "size": 52428800,
    "duration_ms": 45200,
    "started_at": "2026-06-02T14:30:00",
    "stopped_at": "2026-06-02T14:30:45"
  }
]
```

一个单号可以多次录制，每次 stop 会在 videos 数组末尾追加一条。

## 后端模块

### config.yaml

```yaml
stations:
  station-1:
    camera_rtsp: "rtsp://192.168.1.10:554/stream"
    light_port: COM3
    light_channel: 1
  station-2:
    camera_rtsp: "rtsp://192.168.1.11:554/stream"
    light_port: COM3
    light_channel: 2
  station-3:
    camera_rtsp: "rtsp://192.168.1.12:554/stream"
    light_port: COM3
    light_channel: 3
```

- camera_rtsp: 网络摄像头的 RTSP 流地址
- light_port: USB 继电器模块的串口号（多工位共用）
- light_channel: 继电器通道号（1, 2, 3...）

### StationManager

启动时根据 config.yaml 创建所有工位实例。每个工位持有独立的 HardwareController 和 RecordingManager。

```python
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
```

### HardwareController

通过 USB 继电器控制投射灯开关。

```python
class HardwareController:
    def __init__(self, port: str, channel: int)
    def light_on(self) -> None   # 串口发送开通道指令
    def light_off(self) -> None  # 串口发送关通道指令
```

底层使用 pyserial，根据继电器模块协议发送对应通道的开关指令。

### RecordingManager

通过 RTSP 流录制视频。

```python
class RecordingManager:
    def __init__(self, rtsp_url: str, output_dir=\"output/\")
    def start(self, tracking_no: str) -> None    # subprocess.Popen ffmpeg
    def stop(self) -> VideoSegment               # 发 'q' 到 ffmpeg stdin 优雅退出
    @property
    def is_recording(self) -> bool
```

使用 `subprocess.Popen` 调用 ffmpeg，`start()` 时启动进程从 RTSP 流录制 MP4。

`stop()` 时向 ffmpeg stdin 发送 `q` 使其优雅退出（自动完成 MP4 封包），避免 `kill` 导致视频损坏。若超时未退出再强制终止。


### /api/check 内部流程

1. 查询 trackings 表 WHERE tracking_no = ?
2. 未找到 → 返回 {status: "new"}
3. 找到 → 返回对应 status

### /api/start 内部流程

```
1. 查询 trackings，若 status=done → 允许覆盖（重新录制场景）
2. station = station_manager.get_station(station_id)
3. 检查 station.is_recording → 若已在录制则拒绝
4. station.recording.start(tracking_no)   ← 先启动录制
5. station.hardware.light_on()            ← 录制成功后再亮灯
6. UPSERT trackings SET status='recording'
7. 返回 {status: "recording"}
```

> **灯作为录制状态信号**：亮灯 = 录制已正常开启。先确保 RTSP 流连接成功并开始写入视频帧，再亮灯，让员工通过灯光快速确认录制状态。

### /api/stop 内部流程

```
1. station = station_manager.get_station(station_id)
2. segment = station.recording.stop()     ← 先停止录制
3. UPDATE `trackings` SET `status`='done', `videos` 追加 segment  ← 绑定视频
4. station.hardware.light_off()           ← 最后关灯（确认落盘成功）
5. 返回 {`status`: "done", `videos`: [...]}
```

> 灯亮 = 录制进行中。视频安全落盘并绑定单号后，再关灯。

## Android App

三个页面，每次启动都需选择工位：

| 页面 | 功能 |
|------|------|
| 工位选择 | 启动时调用 GET /api/stations，用户选择工位（不持久化） |
| 扫码识别 | 摄像头预览 → OCR/条码提取单号 → 调用 /api/check → 显示对应按钮 |
| 录制中 | 显示单号 + 录制计时 + 「停止录制」按钮 |

页面流转：启动 → 工位选择 → 扫码识别 ⇄ 录制中

## Web 管理端（后续实现）

由 FastAPI 托管静态页面，提供：

- 单号搜索（前缀/后缀/中间匹配）
- 分页列表
- 点击单号查看视频详情

## 技术选型

| 层 | 技术 |
|----|------|
| 后端框架 | Python FastAPI |
| 视频录制 | FFmpeg (subprocess) + RTSP |
| 数据库 | SQLite |
| 灯控硬件 | USB 多路继电器模块 + pyserial |
| 灯具 | 220V LED 射灯（串联继电器常开端） |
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
