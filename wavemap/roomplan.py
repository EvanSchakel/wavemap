from __future__ import annotations

import json
import math
from pathlib import Path


def _mat4_mul_point(m: list[float], x: float, y: float, z: float) -> tuple[float, float, float]:
    # Column-major 4x4 matrix (ARKit / RoomPlan convention)
    nx = m[0] * x + m[4] * y + m[8] * z + m[12]
    ny = m[1] * x + m[5] * y + m[9] * z + m[13]
    nz = m[2] * x + m[6] * y + m[10] * z + m[14]
    return nx, ny, nz


def _wall_endpoints_xz(item: dict, level_mat: list[float]) -> tuple[tuple[float, float], tuple[float, float]]:
    t = item["transform"]
    w = float(item["dimensions"][0]) / 2.0
    p1 = _mat4_mul_point(t, -w, 0.0, 0.0)
    p2 = _mat4_mul_point(t, w, 0.0, 0.0)
    q1 = _mat4_mul_point(level_mat, *p1)
    q2 = _mat4_mul_point(level_mat, *p2)
    return (q1[0], q1[2]), (q2[0], q2[2])


def _box_corners_xz(item: dict, level_mat: list[float]) -> list[tuple[float, float]]:
    t = item["transform"]
    hx = float(item["dimensions"][0]) / 2.0
    hz = float(item["dimensions"][2]) / 2.0
    local = [(-hx, 0.0, -hz), (hx, 0.0, -hz), (hx, 0.0, hz), (-hx, 0.0, hz)]
    pts: list[tuple[float, float]] = []
    for lx, ly, lz in local:
        p = _mat4_mul_point(t, lx, ly, lz)
        q = _mat4_mul_point(level_mat, *p)
        pts.append((q[0], q[2]))
    return pts


def render_openplan3d_svg(bundle_dir: Path, out_svg: Path, out_meta: Path | None = None) -> dict:
    manifest = json.loads((bundle_dir / "manifest.json").read_text(encoding="utf-8"))
    level_mat = manifest.get("sourceToEditedPlan", {}).get(
        "matrix",
        [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    )

    room_entry = next(
        (f for f in manifest.get("files", []) if f.get("originalPath") == "room.json" or f.get("role") == "original-geometry-json"),
        None,
    )
    if not room_entry:
        raise FileNotFoundError("Could not find room.json in OpenPlan3D manifest.json")
    room = json.loads((bundle_dir / room_entry["archivePath"]).read_text(encoding="utf-8"))

    walls = [_wall_endpoints_xz(w, level_mat) for w in room.get("walls", [])]
    doors = [_wall_endpoints_xz(d, level_mat) for d in room.get("doors", [])]
    windows = [_wall_endpoints_xz(w, level_mat) for w in room.get("windows", [])]
    openings = [_wall_endpoints_xz(o, level_mat) for o in room.get("openings", [])]
    objects = [_box_corners_xz(o, level_mat) for o in room.get("objects", [])]

    all_pts = [pt for seg in (walls + doors + windows + openings) for pt in seg]
    for poly in objects:
        all_pts.extend(poly)
    if not all_pts:
        raise ValueError("No geometry points found in room.json")

    min_x = min(p[0] for p in all_pts) - 0.8
    max_x = max(p[0] for p in all_pts) + 0.8
    min_z = min(p[1] for p in all_pts) - 0.8
    max_z = max(p[1] for p in all_pts) + 0.8

    width_m = max_x - min_x
    height_m = max_z - min_z
    scale = 100.0  # 100 px per meter
    svg_w = max(400, int(math.ceil(width_m * scale)))
    svg_h = max(400, int(math.ceil(height_m * scale)))

    def px(x: float, z: float) -> tuple[float, float]:
        return (x - min_x) * scale, (z - min_z) * scale

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}">',
        f'  <rect width="{svg_w}" height="{svg_h}" fill="#11141a" />',
        '  <g stroke="#1e2430" stroke-width="1">',
    ]

    # 1-meter grid
    gx = math.ceil(min_x)
    while gx <= math.floor(max_x):
        x_px, _ = px(gx, min_z)
        lines.append(f'    <line x1="{x_px:.1f}" y1="0" x2="{x_px:.1f}" y2="{svg_h}" />')
        gx += 1
    gz = math.ceil(min_z)
    while gz <= math.floor(max_z):
        _, y_px = px(min_x, gz)
        lines.append(f'    <line x1="0" y1="{y_px:.1f}" x2="{svg_w}" y2="{y_px:.1f}" />')
        gz += 1
    lines.append("  </g>")

    # Objects (furniture/appliances)
    lines.append('  <g fill="#252c3b" stroke="#4b5563" stroke-width="1.5" opacity="0.85">')
    for poly in objects:
        pts_str = " ".join(f"{px(x, z)[0]:.1f},{px(x, z)[1]:.1f}" for x, z in poly)
        lines.append(f'    <polygon points="{pts_str}" />')
    lines.append("  </g>")

    # Walls
    lines.append('  <g stroke="#f3f4f6" stroke-width="7" stroke-linecap="round">')
    for (x1, z1), (x2, z2) in walls:
        ax, ay = px(x1, z1)
        bx, by = px(x2, z2)
        lines.append(f'    <line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" />')
    lines.append("  </g>")

    # Doors & Openings
    lines.append('  <g stroke="#38bdf8" stroke-width="6" stroke-linecap="round">')
    for (x1, z1), (x2, z2) in doors + openings:
        ax, ay = px(x1, z1)
        bx, by = px(x2, z2)
        lines.append(f'    <line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" />')
    lines.append("  </g>")

    # Windows
    if windows:
        lines.append('  <g stroke="#a78bfa" stroke-width="5" stroke-linecap="round">')
        for (x1, z1), (x2, z2) in windows:
            ax, ay = px(x1, z1)
            bx, by = px(x2, z2)
            lines.append(f'    <line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" />')
        lines.append("  </g>")

    # Scale bar (2 meters = 200 px)
    sb_x, sb_y = 24, svg_h - 24
    lines.append(f'  <line x1="{sb_x}" y1="{sb_y}" x2="{sb_x + 200}" y2="{sb_y}" stroke="#22c55e" stroke-width="4" />')
    lines.append(f'  <text x="{sb_x}" y="{sb_y - 8}" fill="#22c55e" font-family="sans-serif" font-size="14" font-weight="bold">2.0 m (grid = 1 m)</text>')
    lines.append("</svg>")

    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text("\n".join(lines) + "\n", encoding="utf-8")

    meta = {
        "width_m": round(width_m, 3),
        "height_m": round(height_m, 3),
        "min_x_m": round(min_x, 3),
        "max_x_m": round(max_x, 3),
        "min_z_m": round(min_z, 3),
        "max_z_m": round(max_z, 3),
        "scale_px_per_m": scale,
        "wall_count": len(walls),
        "door_count": len(doors),
        "object_count": len(objects),
        "walls_m": [[list(a), list(b)] for a, b in walls],
    }
    if out_meta:
        out_meta.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def sync_openplan3d_walk(
    bundle_dir: Path,
    walk_jsonl: Path,
    out_survey_jsonl: Path,
    out_svg: Path,
    out_meta: Path | None = None,
    time_offset_sec: float = 0.0,
) -> dict:
    from datetime import datetime, timezone

    meta = render_openplan3d_svg(bundle_dir, out_svg, out_meta)
    manifest = json.loads((bundle_dir / "manifest.json").read_text(encoding="utf-8"))
    level_mat = manifest.get("sourceToEditedPlan", {}).get(
        "matrix",
        [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    )

    created_str = manifest.get("provenance", {}).get("createdAt")
    if not created_str:
        raise ValueError("manifest.json missing provenance.createdAt")
    created_epoch = datetime.fromisoformat(created_str.replace("Z", "+00:00")).timestamp()

    # Load all frame timestamps and leveled (x, z) poses
    poses: list[tuple[float, float, float]] = []  # (epoch_sec, x_m, z_m)
    raw_frames: list[tuple[float, float, float]] = []
    for f in manifest.get("frames", []):
        mf = bundle_dir / f["metadataFile"]
        if not mf.exists():
            continue
        fd = json.loads(mf.read_text(encoding="utf-8"))
        t = fd.get("time")
        pose = fd.get("cameraPoseARFrame")
        if not isinstance(t, (int, float)) or not isinstance(pose, list) or len(pose) != 16:
            continue
        # Column-major 4x4 translation is indices 12, 13, 14
        lx, _, lz = _mat4_mul_point(level_mat, float(pose[12]), float(pose[13]), float(pose[14]))
        raw_frames.append((float(t), lx, lz))

    if not raw_frames:
        raise ValueError("No valid ARKit camera poses found in OpenPlan3D frames")

    raw_frames.sort(key=lambda item: item[0])
    t0 = raw_frames[0][0]
    for t, lx, lz in raw_frames:
        poses.append((created_epoch + (t - t0) + time_offset_sec, lx, lz))

    min_t, max_t = poses[0][0], poses[-1][0]
    min_x, width_m = meta["min_x_m"], meta["width_m"]
    min_z, height_m = meta["min_z_m"], meta["height_m"]

    walk_rows = [
        json.loads(line)
        for line in walk_jsonl.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    synced: list[dict] = []
    for row in walk_rows:
        ts_str = row.get("timestamp_utc")
        if not ts_str:
            continue
        ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00")).timestamp()
        if ts < min_t - 2.0 or ts > max_t + 2.0:
            continue
        # Nearest pose (binary search)
        lo, hi = 0, len(poses) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if poses[mid][0] < ts:
                lo = mid + 1
            else:
                hi = mid
        if lo > 0 and abs(poses[lo - 1][0] - ts) < abs(poses[lo][0] - ts):
            lo -= 1
        _, px_m, pz_m = poses[lo]
        row["x_m"] = round(px_m, 3)
        row["z_m"] = round(pz_m, 3)
        row["x_norm"] = round(max(0.0, min(1.0, (px_m - min_x) / width_m)), 4)
        row["y_norm"] = round(max(0.0, min(1.0, (pz_m - min_z) / height_m)), 4)
        row["room"] = "auto_walk"
        synced.append(row)

    out_survey_jsonl.parent.mkdir(parents=True, exist_ok=True)
    out_survey_jsonl.write_text(
        "\n".join(json.dumps(r) for r in synced) + ("\n" if synced else ""),
        encoding="utf-8",
    )
    return {
        "frames_loaded": len(poses),
        "walk_samples": len(walk_rows),
        "synced_points": len(synced),
        "scan_duration_sec": round(max_t - min_t, 1),
        "floorplan_svg": str(out_svg),
        "survey_jsonl": str(out_survey_jsonl),
    }
