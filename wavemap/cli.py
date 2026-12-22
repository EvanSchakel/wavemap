from __future__ import annotations

import argparse
import json
from pathlib import Path

from wavemap.collector import run_fast_probe, run_probe
from wavemap.diagnostics import analyze_snapshot, diff_snapshots
from wavemap.heatmap import render_heatmaps
from wavemap.roomplan import sync_openplan3d_walk
from wavemap.survey_ui import serve_survey_ui


def main() -> None:
    parser = argparse.ArgumentParser(prog="wavemap", description="macOS Wi-Fi RF & bufferbloat diagnostics")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_probe = sub.add_parser("probe", help="Run live Wi-Fi, ping, and networkQuality baseline")
    p_probe.add_argument("--out", type=Path, help="Save JSON snapshot to file")
    p_probe.add_argument("--pings", type=int, default=25)
    p_probe.add_argument("--fast", action="store_true", help="Fast RF-only probe (~1.5s, 5x RSSI/SNR avg)")
    p_probe.add_argument("--samples", type=int, default=5, help="RF samples to average in --fast mode")

    p_diff = sub.add_parser("diff", help="Compare before/after JSON snapshots")
    p_diff.add_argument("before", type=Path)
    p_diff.add_argument("after", type=Path)

    p_ui = sub.add_parser("survey-ui", help="Launch local click-to-log floorplan survey web UI")
    p_ui.add_argument("--floorplan", type=Path, required=True, help="Path to exported floorplan PNG/JPG/SVG")
    p_ui.add_argument("--out", type=Path, default=Path("survey.jsonl"), help="Output JSONL file")
    p_ui.add_argument("--port", type=int, default=8765)
    p_ui.add_argument("--no-browser", action="store_true")

    p_hm = sub.add_parser("heatmap", help="Render RBF contour heatmaps from a survey JSONL")
    p_hm.add_argument("survey", type=Path, help="Path to survey.jsonl")
    p_hm.add_argument("--floorplan", type=Path, required=True, help="Path to floorplan image")
    p_hm.add_argument("--out-dir", type=Path, default=Path("heatmaps"))
    p_hm.add_argument("--metric", choices=["rssi_dbm", "snr_db"], default="rssi_dbm")

    p_walk = sub.add_parser("walk", help="Zero-click continuous tri-band RF logger for OpenPlan3D sync")
    p_walk.add_argument("--out", type=Path, required=True, help="Output walk JSONL file")
    p_walk.add_argument("--interval", type=float, default=0.5, help="Pause between scans in seconds")
    p_walk.add_argument("--ssid", action="append", default=[], help="Optional SSID filter (repeatable)")

    p_sync = sub.add_parser("sync-openplan3d", help="Align wavemap walk JSONL with an OpenPlan3D scan bundle")
    p_sync.add_argument("--bundle", type=Path, required=True, help="Unzipped OpenPlan3D bundle directory")
    p_sync.add_argument("--walk", type=Path, required=True, help="Path to walk JSONL from wavemap walk")
    p_sync.add_argument("--out", type=Path, required=True, help="Output synced survey JSONL")
    p_sync.add_argument("--svg", type=Path, required=True, help="Output floorplan SVG path")
    p_sync.add_argument("--offset", type=float, default=0.0, help="Clock offset in seconds if needed")

    args = parser.parse_args()
    if args.cmd == "probe":
        if args.fast:
            snap = run_fast_probe(samples=args.samples, ping_count=min(args.pings, 5))
        else:
            snap = run_probe(ping_count=args.pings)
        snap["findings"] = analyze_snapshot(snap)
        text = json.dumps(snap, indent=2)
        if args.out:
            args.out.write_text(text + "\n", encoding="utf-8")
            print(f"Saved snapshot to {args.out}")
        else:
            print(text)
    elif args.cmd == "diff":
        b = json.loads(args.before.read_text(encoding="utf-8"))
        a = json.loads(args.after.read_text(encoding="utf-8"))
        print(json.dumps(diff_snapshots(b, a), indent=2))
    elif args.cmd == "survey-ui":
        serve_survey_ui(args.floorplan, args.out, port=args.port, open_browser=not args.no_browser)
    elif args.cmd == "heatmap":
        paths = render_heatmaps(args.survey, args.floorplan, args.out_dir, metric=args.metric)
        for p in paths:
            print(f"Wrote {p}")
    elif args.cmd == "walk":
        import time

        args.out.parent.mkdir(parents=True, exist_ok=True)
        print(f"WaveMap Zero-Click Walk Logger -> {args.out} (Ctrl+C to stop)")
        count = 0
        try:
            while True:
                snap = run_fast_probe(samples=1, ping_count=0, scan=True, ssids=args.ssid or None)
                with args.out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(snap) + "\n")
                count += 1
                bands = snap.get("wifi", {}).get("bands", {})
                summary = " | ".join(f"{k}: {v.get('rssi_dbm')} dBm" for k, v in sorted(bands.items()))
                print(f"#{count:03d} [{snap['timestamp_utc'][11:19]}] {summary}", flush=True)
                if args.interval > 0:
                    time.sleep(args.interval)
        except KeyboardInterrupt:
            print(f"\nSaved {count} samples to {args.out}")
    elif args.cmd == "sync-openplan3d":
        res = sync_openplan3d_walk(
            args.bundle,
            args.walk,
            args.out,
            args.svg,
            out_meta=args.svg.with_suffix(".meta.json"),
            time_offset_sec=args.offset,
        )
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
