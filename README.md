# PackageWatcher

离线视频分析工具，逐帧检测快递面单并 OCR 识别快递单号，记录单号与真实时间戳的对应关系。

## 工作原理

```
视频文件 → 按间隔抽帧 → ROI 区域裁剪 → YOLO 面单检测 → PaddleOCR 单号识别 → JSON 存储
```

1. 从监控视频中按固定帧间隔抽帧
2. 按配置的 ROI（感兴趣区域）裁剪画面
3. YOLOv8 检测 ROI 内的快递面单
4. PaddleOCR 识别面单上的快递单号
5. 去重后写入 JSON 文件，同时保存面单截图

视频文件名需包含录制起始时间（如 `camera1_20260601_140000.mp4`），工具会自动计算每一帧对应的真实时间戳。

## 环境要求

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) 包管理器
- YOLO 面单检测模型（需自行训练，见下方说明）

## 安装

```bash
git clone <repo-url>
cd packageWatcher
uv sync
```

## 配置

编辑 `config.yaml`：

```yaml
video:
  sample_interval: 10       # 每 N 帧检测一次

rois:
  - name: "门口"             # ROI 名称
    x: 200                   # 左上角 X 坐标
    y: 100                   # 左上角 Y 坐标
    width: 400               # 宽度
    height: 300              # 高度

yolo:
  model_path: "models/label_detector.pt"  # YOLO 模型路径
  confidence: 0.5                         # 检测置信度阈值

ocr:
  min_confidence: 0.7       # OCR 置信度阈值

output:
  dir: "output"              # 输出目录
  save_screenshots: true     # 是否保存面单截图
```

## 使用

```bash
# 分析视频（从文件名自动解析时间）
uv run package-watcher analyze video.mp4

# 手动指定起始时间
uv run package-watcher analyze video.mp4 --start-time "2026-06-01 14:00:00"

# 使用自定义配置
uv run package-watcher analyze video.mp4 -c my_config.yaml
```

**文件名时间格式**（二选一）：
- `YYYYMMDD_HHMMSS`：`camera1_20260601_140000.mp4`
- `YYYYMMDDHHMMSS`：`cam_20260601140000.mp4`

## 输出

运行后会在 `output/` 下生成：

```
output/
├── results.json           # 识别结果
└── screenshots/           # 面单截图
```

`results.json` 格式：

```json
[
  {
    "tracking_number": "SF1234567890123",
    "video_file": "camera1_20260601_140000.mp4",
    "timestamp_sec": 125.5,
    "time_str": "00:02:05",
    "real_time": "2026-06-01 14:02:05",
    "roi_name": "门口",
    "confidence": 0.92,
    "screenshot": "output/screenshots/SF1234567890123_125.5.jpg"
  }
]
```

相同单号在 30 秒内不重复记录。

## 支持的快递单号格式

| 快递公司 | 格式示例 |
|----------|----------|
| 顺丰 | `SF1234567890123` |
| 圆通 | `YT1234567890123` |
| 京东 | `JD1234567890123` |
| 中通 | `ZTO12345678` / `7123456789012` |
| 韵达 | `4123456789012` |
| 通用 | `1234567890123`（13-18 位纯数字） |

## 模型准备

YOLO 面单检测模型需要自行训练：

1. 从监控视频截取含快递面单的帧 100-200 张
2. 用 LabelImg 或 Roboflow 标注面单区域（单类别：`label`）
3. 基于 YOLOv8n 预训练权重微调
4. 导出为 `models/label_detector.pt`

## 运行测试

```bash
uv run pytest tests/ -v
```

## 项目结构

```
packageWatcher/
├── src/
│   └── package_watcher/
│       ├── main.py             # CLI 入口
│       ├── video_reader.py     # 视频读取 + 时间解析
│       ├── roi_manager.py      # ROI 配置 + 裁剪
│       ├── label_detector.py   # YOLO 面单检测
│       ├── ocr_engine.py       # PaddleOCR 单号识别
│       └── result_store.py     # JSON 存储 + 去重
├── tests/                      # 单元测试
├── config.yaml                 # 默认配置
├── models/                     # YOLO 模型文件
├── output/                     # 运行时输出
└── pyproject.toml
```