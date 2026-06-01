# PackageWatcher 设计文档

> 日期: 2026-06-01 | 版本: v1.2

## 概述

PackageWatcher 是一个离线视频分析工具，逐帧分析视频画面中的指定 ROI 区域，检测快递面单并 OCR 识别快递单号，记录单号与视频时间点（真实时间）的对应关系。

## 技术选型

| 组件 | 选型 | 原因 |
|------|------|------|
| 包管理 | uv | 用户指定 |
| 视频读取 | OpenCV (cv2) | 成熟稳定，抽帧方便 |
| 面单检测 | YOLOv8 | 直接检测快递面单（白色贴纸+条码），特征强，小样本即可微调 |
| OCR 识别 | PaddleOCR | 中文 + 英文混合场景优化好 |
| 存储 | JSON 文件 | 用户指定，后续对接 API |
| 配置 | YAML | 人类可读写，支持注释 |

> **为什么检测面单而非纸箱？**
> - 面单视觉特征明确（白色矩形贴纸 + 条形码 + 黑色文字），比棕色纸箱更易识别
> - 检测到的区域直接喂给 OCR，省去"找盒子→找面单"的中间步骤
> - 前提：摄像头距离 ROI 足够近，面单在画面中可见

## 架构

```
视频文件 ──▶ 抽帧 ──▶ ROI裁剪 ──▶ YOLO面单检测 ──▶ PaddleOCR单号识别 ──▶ JSON存储
```

### 数据流

1. `video_reader` 从视频文件中按固定间隔抽帧，同时从文件名解析起始时间
2. `roi_manager` 根据 YAML 配置对每帧按 ROI 坐标裁剪出子图
3. `label_detector` 在每个 ROI 子图上跑 YOLO，检测快递面单
4. `ocr_engine` 对面单区域做 PaddleOCR 识别，正则匹配快递单号
5. `result_store` 去重后写入 JSON，保存面单截图

### 时间来源

从文件名中解析录制起始时间，加上视频内偏移量得到真实时间戳。

文件名格式约定：`{前缀}_{YYYYMMDD}_{HHMMSS}.mp4` 或 `{前缀}_{YYYYMMDD_HHMMSS}.mp4`

例：`camera1_20260601_140000.mp4` → 起始时间 `2026-06-01 14:00:00`

```
真实时间 = 文件名起始时间 + cv2读出的视频偏移(ms)
```

## 文件结构

```
packageWatcher/
├── config.yaml            # ROI 定义、抽帧间隔、模型路径
├── src/
│   ├── __init__.py
│   ├── main.py            # CLI 入口
│   ├── video_reader.py    # 视频读取 + 抽帧 + 时间解析
│   ├── roi_manager.py     # ROI 配置加载 + 区域裁剪
│   ├── label_detector.py  # YOLO 快递面单检测
│   ├── ocr_engine.py      # PaddleOCR 快递单号识别
│   └── result_store.py    # JSON 读写
├── models/                # YOLO 模型文件 (.pt)
├── output/
│   ├── screenshots/       # 检测到的面单截图
│   └── results.json       # 识别结果
├── docs/superpowers/specs/# 设计文档
├── pyproject.toml         # uv 项目配置
└── README.md
```

## 模块设计

### 1. main.py — CLI 入口

```bash
# 分析视频
uv run python -m src.main analyze video.mp4

# 可选：手动指定起始时间（当文件名不含时间时）
uv run python -m src.main analyze video.mp4 --start-time "2026-06-01 14:00:00"
```

**职责:** 参数解析、模块编排、进度汇报

### 2. video_reader.py — 视频读取 + 时间解析

**输入:** 视频文件路径、抽帧间隔

**输出:** 生成器，逐帧 yield `(frame, frame_index, timestamp_sec, datetime)`

**实现:**
- `cv2.VideoCapture` 打开文件，按间隔跳帧
- 从文件名解析起始时间 `datetime`，加上帧的 `CAP_PROP_POS_MSEC` 偏移得到实际时间

```python
class VideoReader:
    def __init__(self, video_path: str, sample_interval: int = 10,
                 start_time: datetime | None = None):
        ...
    def frames(self) -> Generator[tuple, None, None]:
        """yield (frame, frame_index, timestamp_sec, real_datetime)"""
        ...
    @staticmethod
    def parse_filename_time(filename: str) -> datetime | None:
        """从文件名提取 YYYYMMDD_HHMMSS 或 YYYYMMDDHHMMSS"""
        ...
```

**文件名时间解析规则（优先级）：**
1. `YYYYMMDD_HHMMSS`（下划线分隔）
2. `YYYYMMDDHHMMSS`（连续数字）
3. 都没有 → 用参数 `--start-time`，或报错退出

### 3. roi_manager.py — ROI 管理

**输入:** `config.yaml` 中的 `rois` 列表、完整帧图像

**输出:** 裁剪后的 ROI 子图列表 `[(roi_name, roi_image), ...]`

```python
class ROIManager:
    def __init__(self, config_path: str):
        ...
    def crop_rois(self, frame: np.ndarray) -> list[tuple[str, np.ndarray]]:
        """按配置裁剪每个 ROI 区域，自动做边界检查防止越界"""
        ...
```

### 4. label_detector.py — 面单检测

**输入:** ROI 子图

**输出:** 检测到的面单列表 `[{"bbox": (x,y,w,h), "confidence": 0.92}, ...]`

```python
class LabelDetector:
    def __init__(self, model_path: str, confidence: float = 0.5):
        ...
    def detect(self, image: np.ndarray) -> list[dict]:
        """返回面单检测结果列表"""
        ...
```

### 5. ocr_engine.py — OCR 识别

**输入:** 面单子图（YOLO 检测框内区域）

**输出:** 识别出的快递单号（字符串或 None）

```python
class OCREngine:
    def __init__(self, min_confidence: float = 0.7):
        ...
    def extract_tracking_number(self, image: np.ndarray) -> str | None:
        """对面单图片做 OCR，正则匹配快递单号，返回单号或 None"""
        ...
```

**快递单号格式规则（可扩展）：**

| 快递公司 | 正则示例 |
|----------|----------|
| 顺丰 | `SF\d{12,14}` |
| 圆通 | `YT\d{12,14}` |
| 京东 | `JD\d{12,14}` / `JDV\d{12}` |
| 中通 | `7\d{11,13}` 或 `ZTO\d+` |
| 韵达 | `4\d{11,13}` |
| 通用数字串 | `\d{13,18}` |

### 6. result_store.py — 结果存储

**输入:** 检测结果 dict

**输出:** 写入 `output/results.json`，保存截图到 `output/screenshots/`

```python
class ResultStore:
    def __init__(self, output_dir: str = "output"):
        ...
    def save(self, result: dict):
        """追加一条结果到 JSON，去重（相同单号+30秒内不重复记录）"""
        ...
    def load_all(self) -> list[dict]:
        ...
```

## 配置格式

### config.yaml

```yaml
video:
  sample_interval: 10       # 每N帧抽一帧检测

rois:
  - name: "门口"
    x: 200
    y: 100
    width: 400
    height: 300
  - name: "货架"
    x: 600
    y: 200
    width: 350
    height: 400

yolo:
  model_path: "models/label_detector.pt"
  confidence: 0.5

ocr:
  min_confidence: 0.7

output:
  dir: "output"
  save_screenshots: true
```

### results.json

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

## 依赖项

```
opencv-python>=4.8
ultralytics>=8.0
paddlepaddle>=2.6
paddleocr>=2.7
numpy>=1.24
pyyaml>=6.0
```

## 代码规范

- Python 3.12+，类型注解全覆盖
- 单文件单职责，每个模块不超过 150 行
- 所有配置从 `config.yaml` 读取，不硬编码
- 错误处理：视频文件不存在、文件名不含时间、模型加载失败、OCR 异常都有明确的错误提示和降级策略

## 模型准备（用户侧）

YOLO 面单检测模型需自行训练：

1. **收集数据**：从实际监控视频中截取含快递面单的帧 100-200 张
2. **标注**：用 LabelImg 或 Roboflow 标注面单区域（单类别：`label`）
3. **微调**：基于 YOLOv8n 预训练权重微调，导出为 `models/label_detector.pt`
4. **参考项目**：GitHub 上有 `AI-CAM` 项目（parcel waybill detection，1100 张标注图，YOLOv11），可参考其训练脚本

> 如摄像头场景下面单占比过小（< 50px），可退回检测快递盒再裁面单的方案。

## 待定 / 未来扩展

- 按单号查询功能
- API 对接（用户后期需求，替换 JSON 存储）
- RTSP 流支持
- 多视频并行处理
- Web 查询界面
