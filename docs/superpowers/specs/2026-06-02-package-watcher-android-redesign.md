# PackageWatcher Redesign — Android App + Python Backend

> 设计文档 · 2026-06-02 · 状态: 待实现

## 概述

从原有的 Python 离线视频分析管线，转向 **Android App + Python 后端** 的实时录制方案。

核心变化：不再事后分析视频，而是在录制时就通过手机拍照识别单号，后端控制摄像头录制并绑定单号。

## 硬件拓扑

`
┌─────────────────┐     HTTP/JSON      ┌─────────────────────────────┐
│   Android App    │ ◄────────────────► │     Python FastAPI Server    │
│   (拍照+条码OCR) │                    │                              │
│                  │                    │  /api/check  /api/start      │
│                  │                    │  /api/stop   /api/trackings  │
└─────────────────┘                    │                              │
                                       │  ┌──────────────────────┐   │
┌─────────────────┐                    │  │ HardwareController   │   │
│   投射灯 💡      │ ◄──── 串口 ────── │  │ (串口/GPIO)          │   │
└─────────────────┘                    │  └──────────────────────┘   │
                                       │  ┌──────────────────────┐   │
┌─────────────────┐                    │  │ RecordingManager     │   │
│  USB 摄像头 📹   │ ◄──── USB ─────── │  │ (OpenCV → .mp4)      │   │
└─────────────────┘                    │  └──────────────────────┘   │
                                       │  ┌──────────────────────┐   │
                                       │  │ SQLite (trackings)   │   │
                                       │  └──────────────────────┘   │
                                       └─────────────────────────────┘
`

- **Android 手机**：仅用于拍照识别条码/文字，不参与录制
- **USB 摄像头**：固定安装，由后端控制录制
- **投射灯**：后端通过串口/GPIO 控制开关
- **后端 PC**：运行 FastAPI 服务，连接摄像头和投射灯

## 用户操作流程

### 场景一：新单号 → 开始录制

1. 用户对准快递面单拍照
2. App 通过 OCR/条码识别提取单号
3. App 调用 POST /api/check → 返回 {status: "new"}
4. App 显示「开启录制」按钮
5. 用户点击 → POST /api/start
6. 后端：开灯 → 启动摄像头录制 → 写入记录(status=recording)
7. App 显示「录制中...」+ 计时器

### 场景二：已有单号

- status: "done" → App 显示「重新录制」（确认后覆盖）
- status: "recording" → App 显示「停止录制」

### 停止录制

- 用户点击「停止录制」按钮，或再次扫码同一单号
- POST /api/stop → 后端：停止录制 → 关灯 → 绑定视频 → status=done

## API 设计

所有接口使用 JSON，Base URL 为后端服务地址。

### POST /api/check

`
请求: {tracking_no: "SF1234567890"}
响应: {status: "new" | "recording" | "done", tracking_no: "SF1234567890"}
`

### POST /api/start

`
请求: {tracking_no: "SF1234567890"}
响应: {status: "recording" | "exists" | "already_recording", tracking_no: "SF1234567890"}
`

同一时间只能有一个单号在录制。若已有单号 status=recording，返回 lready_recording。

### POST /api/stop

`
请求: {tracking_no: "SF1234567890"}
响应: {status: "done", tracking_no: "SF1234567890", videos: [...]}
`

### GET /api/trackings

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

仅一张表：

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

### /api/start 内部流程

1. 检查是否已有 recording 状态记录 → 拒绝
2. hardware.light_on()
3. ecording.start(tracking_no)
4. UPSERT trackings SET status='recording'
5. 返回 {status: "recording"}

### /api/stop 内部流程

1. segment = recording.stop()
2. hardware.light_off()
3. UPDATE trackings SET status='done', videos 追加 segment
4. 返回 {status: "done", videos: [...]}

## Android App

仅两个页面，功能聚焦在录制工作流：

| 页面 | 功能 |
|------|------|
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

1. Python 后端：FastAPI + SQLite + HardwareController + RecordingManager
2. Android App：扫码识别 + 录制控制
3. 端到端联调

**后续实现：**

- Web 管理端（单号列表 + 视频查看）
- 视频播放功能
