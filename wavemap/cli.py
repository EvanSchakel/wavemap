from __future__ import annotations

import argparse
import json
from pathlib import Path
from wavemap.collector import run_probe
from wavemap.diagnostics import analyze_snapshot, diff_snapshots


def main() -> None:
    parser = argparse.ArgumentParser(prog="wavemap", description="macOS Wi-Fi RF & bufferbloat diagnostics")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_probe = sub.add_parser("probe", help="Run live Wi-Fi, ping, and networkQuality baseline")
    p_probe.add_argument("--out", type=Path, help="Save JSON snapshot to file")
    p_probe.add_argument("--pings", type=int, default=25)

    p_diff = sub.add_parser("diff", help="Compare before/after JSON snapshots")
    p_diff.add_argument("before", type=Path)
    p_diff.add_argument("after", type=Path)

    args = parser.parse_args()
    if args.cmd == "probe":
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


if __name__ == "__main__":
    main()
