import argparse
import sys
from datetime import datetime
from pathlib import Path

from package_watcher.video_reader import VideoReader
from package_watcher.roi_manager import ROIManager
from package_watcher.label_detector import LabelDetector
from package_watcher.ocr_engine import OCREngine
from package_watcher.result_store import ResultStore


def main():
    parser = argparse.ArgumentParser(
        description="PackageWatcher - Detect package labels and OCR tracking numbers"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze", help="Analyze a video file")
    analyze_parser.add_argument("video", help="Path to video file")
    analyze_parser.add_argument(
        "-c", "--config", default="config.yaml", help="Path to config file"
    )
    analyze_parser.add_argument(
        "--start-time",
        help="Start time (YYYY-MM-DD HH:MM:SS) for videos without timestamp in filename",
    )

    args = parser.parse_args()

    if args.command == "analyze":
        return run_analyze(args)

    return 0


def run_analyze(args) -> int:
    import yaml

    with open(args.config, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    sample_interval = config.get("video", {}).get("sample_interval", 10)
    output_dir = config.get("output", {}).get("dir", "output")
    save_screenshots = config.get("output", {}).get("save_screenshots", True)
    yolo_model = config.get("yolo", {}).get("model_path", "models/label_detector.pt")
    yolo_conf = config.get("yolo", {}).get("confidence", 0.5)
    ocr_conf = config.get("ocr", {}).get("min_confidence", 0.7)

    start_time = None
    if args.start_time:
        start_time = datetime.strptime(args.start_time, "%Y-%m-%d %H:%M:%S")

    try:
        reader = VideoReader(args.video, sample_interval, start_time)
        roi_manager = ROIManager(args.config)
        detector = LabelDetector(yolo_model, yolo_conf)
        ocr = OCREngine(ocr_conf)
        store = ResultStore(output_dir)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    video_name = Path(args.video).name
    frame_count = 0
    detection_count = 0
    ocr_success_count = 0

    print(f"Video: {video_name}")
    print(f"Start time: {reader.start_time}")
    print(f"ROIs: {[r.name for r in roi_manager.rois]}")
    print(f"Processing...")

    for frame, frame_idx, ts_sec, real_time in reader.frames():
        frame_count += 1

        rois = roi_manager.crop_rois(frame)

        for roi_name, roi_image in rois:
            detections = detector.detect(roi_image)

            for det in detections:
                detection_count += 1
                x, y, w, h = det["bbox"]

                label_image = roi_image[y : y + h, x : x + w]

                # YOLO bbox 越界或零宽高时切片为空数组，跳过避免 OCR 崩溃
                if label_image.size == 0:
                    continue

                tracking_number = ocr.extract_tracking_number(label_image)

                if tracking_number is None:
                    continue

                ocr_success_count += 1

                total_seconds = int(ts_sec)
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

                result = {
                    "tracking_number": tracking_number,
                    "video_file": video_name,
                    "timestamp_sec": round(ts_sec, 1),
                    "time_str": time_str,
                    "real_time": real_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "roi_name": roi_name,
                    "confidence": round(det["confidence"], 2),
                    "screenshot": "",
                }

                if save_screenshots:
                    ss_path = store.save_screenshot(
                        label_image, tracking_number, ts_sec
                    )
                    result["screenshot"] = ss_path

                saved = store.save(result)
                if saved:
                    print(f"  {tracking_number} @ {time_str} [{roi_name}]")

    print(f"\nDone. Frames: {frame_count}, Detections: {detection_count}, OCR hits: {ocr_success_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
