# PackageWatcher

多工位快递包裹录制系统。Android App 拍照识别单号，Python 后端控制 RTSP 摄像头和灯光进行视频录制，单号与视频片段自动绑定。

## 系统架构

```
Android App (拍照+条码) ──HTTP──► Python FastAPI 后端 ──► RTSP 摄像头 + USB 继电器灯
                                      │
                                   SQLite
```

- **Android App**：工位选择 → 扫码识别单号 → 控制录制启停
- **Python 后端**：FastAPI 提供 REST API，StationManager 管理多工位硬件
- **硬件**：RTSP 网络摄像头录制、USB 继电器控制 220V LED 射灯

## 环境要求

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) 包管理器
- ffmpeg（命令行可用）
- RTSP 网络摄像头
- USB 多路继电器模块

## 安装

```bash
git clone <repo-url>
cd packageWatcher
uv sync
```

## 配置

编辑 `config.yaml`：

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

output_dir: output/
database_path: data/trackings.db
```

- `camera_rtsp`: 网络摄像头 RTSP 流地址
- `light_port`: USB 继电器串口号（多工位共用）
- `light_channel`: 继电器通道号

## 启动后端

```bash
uv run uvicorn package_watcher.server:app --host 0.0.0.0 --port 8000
```

API 文档自动生成：http://localhost:8000/docs

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/stations` | 工位列表 |
| POST | `/api/check` | 查询单号状态 |
| POST | `/api/start` | 开始录制（需 station_id） |
| POST | `/api/stop` | 停止录制（需 station_id） |
| GET | `/api/trackings` | 单号列表（支持 ?q= 搜索 + 分页） |
| GET | `/api/trackings/{id}` | 单号详情（含视频） |

### 状态说明

| status | 含义 | App 显示 |
|--------|------|----------|
| `new` | 从未录制 | 开启录制 |
| `recording` | 正在录制中 | 停止录制 |
| `done` | 已录制完成 | 重新录制 |

## 录制流程

**开始录制：** 启动 ffmpeg 录制 → 成功后亮灯（信号：录制正常）→ 写入 DB

**停止录制：** 发送 `q` 到 ffmpeg 优雅退出 → 绑定视频到单号 → 关灯

## 运行测试

```bash
uv run pytest tests/ -v
```

## Android App

项目位于 `android/` 目录，使用 Android Studio 打开编译。

页面流程：启动 → 选择工位 → 扫码识别 → 录制控制

技术栈：Kotlin, CameraX, ML Kit Barcode Scanning, Retrofit

## 项目结构

```
packageWatcher/
├── src/package_watcher/
│   ├── server.py              # FastAPI 服务 + 路由
│   ├── config.py              # 配置加载
│   ├── db.py                  # SQLite CRUD
│   ├── models.py              # Pydantic 模型
│   ├── station_manager.py     # 工位编排
│   ├── hardware_controller.py # USB 继电器灯控
│   └── recording_manager.py   # ffmpeg RTSP 录制
├── tests/                     # 22 个单元测试
├── android/                   # Android App 源码
├── docs/superpowers/
│   ├── specs/                 # 设计文档
│   └── plans/                 # 实现计划
├── config.yaml                # 默认配置
└── pyproject.toml
```
