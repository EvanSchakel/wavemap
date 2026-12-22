from __future__ import annotations

import json
from pathlib import Path


def render_heatmaps(
    survey_jsonl: Path,
    floorplan: Path,
    out_dir: Path,
    metric: str = "rssi_dbm",
) -> list[Path]:
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        from PIL import Image
        from scipy.interpolate import RBFInterpolator
    except ImportError as exc:
        raise RuntimeError(
            "Heatmap rendering requires scipy, matplotlib, and pillow. "
            "Install with: pip install scipy matplotlib pillow"
        ) from exc

    rows = [
        json.loads(line)
        for line in survey_jsonl.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        raise ValueError(f"No points found in {survey_jsonl}")

    img = Image.open(floorplan).convert("RGBA")
    width, height = img.size
    out_dir.mkdir(parents=True, exist_ok=True)

    bands_found = set()
    for r in rows:
        w = r.get("wifi", {})
        if isinstance(w.get("bands"), dict):
            bands_found.update(w["bands"].keys())
        elif w.get("band_label"):
            bands_found.add(w["band_label"])

    groups: list[tuple[str, list[tuple[float, float, float]]]] = []
    # Active-link combined map
    active_pts = [
        (p["x_norm"] * width, p["y_norm"] * height, p.get("wifi", {}).get(metric))
        for p in rows
        if isinstance(p.get("wifi", {}).get(metric), (int, float))
    ]
    groups.append(("active_all", active_pts))

    # Per-band maps from wifi.bands[b] (captured automatically on every click!)
    for b in sorted(bands_found):
        b_pts = []
        for p in rows:
            w = p.get("wifi", {})
            val = None
            if isinstance(w.get("bands"), dict) and b in w["bands"]:
                val = w["bands"][b].get(metric)
            elif w.get("band_label") == b:
                val = w.get(metric)
            if isinstance(val, (int, float)):
                b_pts.append((p["x_norm"] * width, p["y_norm"] * height, val))
        groups.append((b, b_pts))

    written: list[Path] = []
    for label, valid in groups:
        if len(valid) < 3:
            continue

        coords = np.array([[v[0], v[1]] for v in valid], dtype=float)
        values = np.array([v[2] for v in valid], dtype=float)

        gx = np.linspace(0, width, 240)
        gy = np.linspace(0, height, 240)
        xx, yy = np.meshgrid(gx, gy)
        grid_pts = np.column_stack([xx.ravel(), yy.ravel()])

        rbf = RBFInterpolator(coords, values, kernel="thin_plate_spline", smoothing=2.0)
        zz = rbf(grid_pts).reshape(xx.shape)

        fig, ax = plt.subplots(figsize=(10, 8), dpi=150)
        ax.imshow(img)
        vmin, vmax = (-85, -40) if metric == "rssi_dbm" else (10, 50)
        contour = ax.contourf(xx, yy, zz, levels=18, cmap="RdYlGn", alpha=0.55, vmin=vmin, vmax=vmax)
        ax.scatter(coords[:, 0], coords[:, 1], c=values, cmap="RdYlGn", vmin=vmin, vmax=vmax, edgecolors="black", s=45, zorder=5)
        cbar = fig.colorbar(contour, ax=ax, shrink=0.8)
        cbar.set_label("RSSI (dBm)" if metric == "rssi_dbm" else "SNR (dB)")
        ax.set_title(f"WaveMap {metric.upper()} — {label} ({len(valid)} pts)")
        ax.axis("off")

        safe_label = label.replace(".", "_")
        out_path = out_dir / f"heatmap_{metric}_{safe_label}.png"
        fig.tight_layout()
        fig.savefig(out_path)
        plt.close(fig)
        written.append(out_path)

    return written
