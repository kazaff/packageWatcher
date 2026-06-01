# AGENTS.md — PackageWatcher

> AI agent instructions for the PackageWatcher codebase.

## Project Summary

PackageWatcher is an offline video analysis pipeline that detects package labels (waybills) in video frames using YOLOv8, extracts tracking numbers via PaddleOCR, and records timestamped results to JSON. The pipeline runs as a single CLI command (`uv run package-watcher analyze`).

## Tech Stack

- **Python** 3.12+
- **uv** for dependency management
- **OpenCV** (cv2) for video reading and image manipulation
- **YOLOv8** (ultralytics) for label detection
- **PaddleOCR** for optical character recognition
- **PyYAML** for configuration
- **pytest** for testing
- **numpy** throughout for array operations

## Code Architecture

The data flow is a strict pipeline:

```
Video file → VideoReader.frames() → ROIManager.crop_rois() → LabelDetector.detect() → OCREngine.extract_tracking_number() → ResultStore.save()
```

Each module is a single class in a single file under `src/package_watcher/`:

| Module | Class | Responsibility |
|--------|-------|----------------|
| `src/package_watcher/video_reader.py` | `VideoReader` | Open video, yield sampled frames with computed real timestamps |
| `src/package_watcher/roi_manager.py` | `ROIManager`, `ROIConfig` | Load ROI definitions from YAML, crop frames to ROI sub-images |
| `src/package_watcher/label_detector.py` | `LabelDetector` | Run YOLO inference on an image, return detected label bounding boxes |
| `src/package_watcher/ocr_engine.py` | `OCREngine` | Run PaddleOCR on a label crop, regex-match tracking numbers |
| `src/package_watcher/result_store.py` | `ResultStore` | Append results to JSON, deduplicate (same number within 30s), save screenshots |
| `src/package_watcher/main.py` | (CLI functions) | Parse args, wire modules together, print progress |

## Coding Conventions

- **Python 3.12+ type hints required** on all public method signatures.
- **Single-responsibility classes**: each module owns one concept. Keep modules under ~150 lines.
- **No hardcoded paths**: all paths come from `config.yaml` or CLI args.
- **Lazy initialization**: heavyweight dependencies (PaddleOCR) are loaded on first use, not at import time.
- **Error handling**: raise specific exceptions (`FileNotFoundError`, `ValueError`) for recoverable config errors. Let unexpected errors propagate naturally.
- **Test against the public API**: write tests through class constructors and methods; do not test private internals.
- **Tests use `tmp_path` or `tempfile`** fixtures for isolation; never write to real project directories in tests.
- **Deduplication**: `ResultStore` uses a 30-second window. Same tracking number within that window is skipped.
- **Prefer generator patterns** for streaming data (see `VideoReader.frames()`).
- **No print-based logging in library modules** — only `main.py` prints to stdout/stderr.
- **Import style**: use `from package_watcher.xxx import ClassName` for all internal imports.

## Project Structure

```
packageWatcher/
├── src/
│   └── package_watcher/     # Application package
│       ├── __init__.py
│       ├── main.py           # CLI entry, module wiring
│       ├── video_reader.py   # Video I/O + timestamp parsing
│       ├── roi_manager.py    # ROI config + cropping
│       ├── label_detector.py # YOLO detection
│       ├── ocr_engine.py     # PaddleOCR + regex matching
│       └── result_store.py   # JSON persistence + dedup
├── tests/                    # pytest tests
│   ├── test_video_reader.py
│   ├── test_roi_manager.py
│   ├── test_label_detector.py
│   ├── test_ocr_engine.py
│   └── test_result_store.py
├── config.yaml               # Default configuration
├── docs/superpowers/
│   ├── specs/                # Design documents
│   └── plans/                # Implementation plans
├── models/                   # YOLO model files (gitignored)
├── output/                   # Runtime results (gitignored)
├── pyproject.toml            # uv project config + entry point
└── uv.lock                   # Locked dependencies
```

## Running Commands

```bash
# Install dependencies
uv sync

# Run all tests
uv run pytest tests/ -v

# Run a single test file
uv run pytest tests/test_video_reader.py -v

# Show CLI help
uv run package-watcher --help
uv run package-watcher analyze --help

# Analyze a video
uv run package-watcher analyze video.mp4
uv run package-watcher analyze video.mp4 --start-time "2026-06-01 14:00:00"
```

## Key Decisions

1. **Detect labels directly (not boxes)**: The YOLO model targets package waybills (white stickers with barcodes) rather than cardboard boxes. This skips a two-stage detection pipeline.
2. **Filename-based timestamps**: Start time is parsed from the video filename (`YYYYMMDD_HHMMSS` or `YYYYMMDDHHMMSS`), with `--start-time` as fallback.
3. **Regex-based tracking number extraction**: After OCR, tracking numbers are matched against known carrier patterns (SF, YT, JD, ZTO, etc.) before a generic 13-18 digit fallback.
4. **Dedup, not dedup-by-default-off**: Duplicate detection is always on with a hardcoded 30s window to avoid noise from consecutive frames.