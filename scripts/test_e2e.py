"""End-to-end test: records a video through the full API workflow."""
import argparse, httpx, time, sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="PackageWatcher E2E test")
    parser.add_argument("--base-url", default="http://127.0.0.1:8888")
    parser.add_argument("--station", default="station-1")
    parser.add_argument("--tracking-no", default=None)
    parser.add_argument("--duration", type=int, default=5, help="Recording duration in seconds")
    args = parser.parse_args()

    tracking_no = args.tracking_no or f"E2E-{int(time.time()) % 100000}"
    c = httpx.Client(base_url=args.base_url, timeout=15)

    # 1. Check stations
    r = c.get("/api/stations")
    if r.status_code != 200:
        print(f"FAIL: stations returned {r.status_code}")
        sys.exit(1)
    stations = r.json()
    print(f"STATIONS: 200 {stations}")

    # 2. Check tracking
    r = c.post("/api/check", json={"tracking_no": tracking_no})
    if r.status_code != 200:
        print(f"FAIL: check returned {r.status_code}")
        sys.exit(1)
    print(f"CHECK: {r.status_code} {r.json()}")

    # 3. Start recording
    r = c.post("/api/start", json={"station_id": args.station, "tracking_no": tracking_no})
    if r.status_code != 200:
        print(f"FAIL: start returned {r.status_code} {r.text}")
        sys.exit(1)
    print(f"START: {r.status_code} {r.json()}")

    # 4. Wait for recording
    print(f"Recording {args.duration}s...")
    time.sleep(args.duration)

    # 5. Stop recording
    r = c.post("/api/stop", json={"station_id": args.station, "tracking_no": tracking_no})
    if r.status_code != 200:
        print(f"FAIL: stop returned {r.status_code} {r.text}")
        sys.exit(1)
    segs = r.json()["videos"]
    for seg in segs:
        size_kb = seg["size"] / 1024
        dur_s = seg["duration_ms"] / 1000
        status = "[OK]" if seg["size"] > 1000 else "[WARN] (small file -- check RTSP stream)"
        print(f"STOP:  200 file={Path(seg['file']).name} size={size_kb:.0f}KB dur={dur_s:.1f}s {status}")

    print("\n[OK] E2E test PASSED")


if __name__ == "__main__":
    main()
