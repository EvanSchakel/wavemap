from __future__ import annotations

import json
import mimetypes
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from wavemap.collector import run_fast_probe, run_probe
from wavemap.diagnostics import analyze_snapshot

HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>WaveMap — Click-to-Log Wi-Fi Survey</title>
<style>
  :root { color-scheme: dark; }
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #0f1115; color: #e6e8ec; display: flex; flex-direction: column; height: 100vh; }
  header { padding: 10px 14px; background: #171a21; border-bottom: 1px solid #2a2f3a; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
  header input, header select, header button { background: #222733; color: #e6e8ec; border: 1px solid #384052; border-radius: 6px; padding: 6px 10px; font-size: 13px; }
  header button { cursor: pointer; font-weight: 600; }
  header button:hover { background: #2d3445; }
  header button.active { background: #2563eb; border-color: #3b82f6; }
  #status { margin-left: auto; font-size: 13px; color: #9ca3af; }
  main { flex: 1; display: flex; overflow: hidden; }
  #stage { flex: 1; position: relative; overflow: auto; display: flex; align-items: center; justify-content: center; background: #0b0d11; padding: 16px; }
  #map-wrap { position: relative; display: inline-block; cursor: crosshair; }
  #floorplan { display: block; max-width: 100%; max-height: calc(100vh - 90px); user-select: none; border: 1px solid #2a2f3a; border-radius: 6px; }
  .dot { position: absolute; width: 16px; height: 16px; margin: -8px 0 0 -8px; border-radius: 50%; border: 2px solid #fff; box-shadow: 0 1px 4px rgba(0,0,0,.7); pointer-events: none; font-size: 9px; display: flex; align-items: center; justify-content: center; font-weight: 700; color: #000; }
  aside { width: 300px; background: #14171d; border-left: 1px solid #2a2f3a; padding: 12px; overflow-y: auto; font-size: 12px; }
  .pt { padding: 7px 8px; border-bottom: 1px solid #232833; }
  .pt strong { color: #f3f4f6; }
  .muted { color: #9ca3af; }
</style>
</head>
<body>
<header>
  <strong>WaveMap</strong>
  <input id="room" placeholder="Room label (e.g. Living Room)" value="Living Room" />
  <select id="mode">
    <option value="fast">Fast RF (~1.5s, 5x avg)</option>
    <option value="full">Full + Bufferbloat (~25s)</option>
  </select>
  <select id="bandFilter">
    <option value="all">Show: All Bands</option>
    <option value="2.4GHz">Show: 2.4 GHz</option>
    <option value="5GHz">Show: 5 GHz</option>
    <option value="6GHz">Show: 6 GHz</option>
  </select>
  <button id="undoBtn" type="button">Undo Last</button>
  <span id="status">Click anywhere on the floorplan to log a point.</span>
</header>
<main>
  <div id="stage">
    <div id="map-wrap">
      <img id="floorplan" src="/floorplan" alt="Floorplan" />
      <div id="dots"></div>
    </div>
  </div>
  <aside>
    <div style="margin-bottom:8px;"><strong>Logged Points (<span id="count">0</span>)</strong></div>
    <div id="list"></div>
  </aside>
</main>
<script>
let points = [];
let busy = false;
const img = document.getElementById('floorplan');
const dotsEl = document.getElementById('dots');
const listEl = document.getElementById('list');
const countEl = document.getElementById('count');
const statusEl = document.getElementById('status');
const bandFilter = document.getElementById('bandFilter');

function rssiColor(rssi) {
  if (rssi == null) return '#9ca3af';
  if (rssi >= -55) return '#22c55e';
  if (rssi >= -67) return '#84cc16';
  if (rssi >= -75) return '#eab308';
  if (rssi >= -82) return '#f97316';
  return '#ef4444';
}

function bandReading(p, filter) {
  if (!p.wifi) return null;
  if (filter === 'all') return { rssi_dbm: p.wifi.rssi_dbm, snr_db: p.wifi.snr_db, label: p.wifi.band_label || '?' };
  if (p.wifi.bands && p.wifi.bands[filter]) {
    return { ...p.wifi.bands[filter], label: filter };
  }
  if (p.wifi.band_label === filter) {
    return { rssi_dbm: p.wifi.rssi_dbm, snr_db: p.wifi.snr_db, label: filter };
  }
  return null;
}

function render() {
  const filter = bandFilter.value;
  const visible = points.map(p => ({ p, r: bandReading(p, filter) })).filter(x => x.r !== null);
  countEl.textContent = `${visible.length} / ${points.length}`;
  dotsEl.innerHTML = '';
  for (const { p, r } of visible) {
    const d = document.createElement('div');
    d.className = 'dot';
    d.style.left = (p.x_norm * 100) + '%';
    d.style.top = (p.y_norm * 100) + '%';
    d.style.background = rssiColor(r.rssi_dbm);
    const bSummary = p.wifi?.bands
      ? Object.entries(p.wifi.bands).map(([k, v]) => `${k}: ${v.rssi_dbm} dBm`).join(' | ')
      : `${r.label}: ${r.rssi_dbm} dBm`;
    d.title = `${p.room} | ${bSummary}`;
    dotsEl.appendChild(d);
  }
  listEl.innerHTML = visible.slice().reverse().map(({ p, r }) => {
    const bandsHtml = p.wifi?.bands
      ? Object.entries(p.wifi.bands).map(([k, v]) => `${k}: <strong>${v.rssi_dbm}</strong>`).join(' · ')
      : `RSSI: <strong>${r.rssi_dbm ?? '?'} dBm</strong>`;
    return `
    <div class="pt">
      <div><strong>${p.room || 'Point'}</strong> <span class="muted">(active: ${p.wifi?.band_label || '?'} ch ${p.wifi?.channel ?? '?'})</span></div>
      <div>${bandsHtml} dBm</div>
      <div class="muted">SNR: ${r.snr_db ?? '?'} dB · Tx: ${p.wifi?.tx_rate_mbps ?? '?'} Mbps · gw p95: ${p.gateway_ping?.p95_ms ?? 'n/a'} ms</div>
    </div>`;
  }).join('');
}

async function loadPoints() {
  const res = await fetch('/api/points');
  points = await res.json();
  render();
}

img.addEventListener('click', async (ev) => {
  if (busy) return;
  const rect = img.getBoundingClientRect();
  const x_norm = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
  const y_norm = Math.max(0, Math.min(1, (ev.clientY - rect.top) / rect.height));
  const room = document.getElementById('room').value.trim() || 'Unlabeled';
  const mode = document.getElementById('mode').value;

  busy = true;
  statusEl.textContent = mode === 'full' ? `Running FULL probe at ${room}... (~25s)` : `Sampling RF at ${room}... (~1.5s)`;
  try {
    const res = await fetch('/api/sample', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ x_norm, y_norm, room, mode })
    });
    const pt = await res.json();
    if (!res.ok) throw new Error(pt.error || 'Sample failed');
    points.push(pt);
    render();
    statusEl.textContent = `Logged ${room}: ${pt.wifi?.band_label || '?'} RSSI ${pt.wifi?.rssi_dbm} dBm, SNR ${pt.wifi?.snr_db} dB`;
  } catch (err) {
    statusEl.textContent = 'Error: ' + err.message;
  } finally {
    busy = false;
  }
});

document.getElementById('undoBtn').addEventListener('click', async () => {
  if (busy || !points.length) return;
  const res = await fetch('/api/undo', { method: 'POST' });
  if (res.ok) {
    points.pop();
    render();
    statusEl.textContent = 'Removed last point.';
  }
});

bandFilter.addEventListener('change', render);
loadPoints();
</script>
</body>
</html>
"""


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(json.dumps(r) for r in rows)
    path.write_text((text + "\n") if text else "", encoding="utf-8")


def serve_survey_ui(floorplan: Path, out_jsonl: Path, host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    floorplan = floorplan.resolve()
    out_jsonl = out_jsonl.resolve()
    if not floorplan.exists():
        raise FileNotFoundError(f"Floorplan not found: {floorplan}")

    mime_type, _ = mimetypes.guess_type(str(floorplan))
    mime_type = mime_type or "application/octet-stream"

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, payload: object, status: int = 200) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/":
                body = HTML_PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/floorplan":
                body = floorplan.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mime_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/points":
                self._send_json(_read_jsonl(out_jsonl))
            else:
                self.send_error(404)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            if path == "/api/sample":
                length = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                mode = req.get("mode", "fast")
                try:
                    snap = run_probe(ping_count=15) if mode == "full" else run_fast_probe(samples=3, ping_count=3, scan=True)
                    snap["findings"] = analyze_snapshot(snap)
                    snap["x_norm"] = float(req["x_norm"])
                    snap["y_norm"] = float(req["y_norm"])
                    snap["room"] = str(req.get("room", "Unlabeled"))
                    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
                    with out_jsonl.open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(snap) + "\n")
                    self._send_json(snap)
                except Exception as exc:  # noqa: BLE001 - isolate failed samples at the HTTP boundary
                    self._send_json({"error": str(exc)}, status=500)
            elif path == "/api/undo":
                rows = _read_jsonl(out_jsonl)
                if rows:
                    rows.pop()
                    _write_jsonl(out_jsonl, rows)
                self._send_json({"remaining": len(rows)})
            else:
                self.send_error(404)

    url = f"http://{host}:{port}"
    print(f"WaveMap Survey UI running at {url}")
    print(f"Floorplan: {floorplan}")
    print(f"Logging to: {out_jsonl} (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    server = ThreadingHTTPServer((host, port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped WaveMap Survey UI.")
    finally:
        server.server_close()
