from __future__ import annotations

import json
import re
import statistics
import subprocess
from datetime import datetime, timezone

SWIFT_COREWLAN = r"""
import CoreWLAN
import Foundation

var out: [String: Any] = [:]
if let iface = CWWiFiClient.shared().interface() {
    out["interface"] = iface.interfaceName ?? ""
    out["rssi_dbm"] = iface.rssiValue()
    out["noise_dbm"] = iface.noiseMeasurement()
    out["snr_db"] = iface.rssiValue() - iface.noiseMeasurement()
    out["tx_rate_mbps"] = iface.transmitRate()
    if let ch = iface.wlanChannel() {
        out["channel"] = ch.channelNumber
        out["band"] = ch.channelBand.rawValue
        out["width"] = ch.channelWidth.rawValue
    }
    if let nets = try? iface.scanForNetworks(withName: nil) {
        var counts: [String: Int] = [:]
        for n in nets {
            if let c = n.wlanChannel {
                let k = "band=\(c.channelBand.rawValue):ch=\(c.channelNumber):w=\(c.channelWidth.rawValue)"
                counts[k, default: 0] += 1
            }
        }
        out["nearby_ap_count"] = nets.count
        out["nearby_channels"] = counts
    }
}
if let data = try? JSONSerialization.data(withJSONObject: out, options: []),
   let str = String(data: data, encoding: .utf8) {
    print(str)
}
"""


def collect_corewlan() -> dict:
    proc = subprocess.run(["swift", "-e", SWIFT_COREWLAN], capture_output=True, text=True, check=True)
    return json.loads(proc.stdout.strip() or "{}")


def default_gateway() -> str | None:
    proc = subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True, check=False)
    m = re.search(r"gateway:\s+(\S+)", proc.stdout)
    return m.group(1) if m else None


def collect_ping_stats(host: str, count: int = 25) -> dict:
    proc = subprocess.run(
        ["ping", "-c", str(count), "-i", "0.2", host],
        capture_output=True,
        text=True,
        check=False,
    )
    times = [float(x) for x in re.findall(r"time=([0-9.]+)\s*ms", proc.stdout)]
    if not times:
        return {"host": host, "samples": 0, "loss_pct": 100.0}
    times_sorted = sorted(times)
    p95_idx = min(len(times_sorted) - 1, int(0.95 * len(times_sorted)))
    return {
        "host": host,
        "samples": len(times),
        "loss_pct": round(100.0 * (count - len(times)) / count, 2),
        "min_ms": round(times_sorted[0], 2),
        "avg_ms": round(statistics.mean(times), 2),
        "p95_ms": round(times_sorted[p95_idx], 2),
        "max_ms": round(times_sorted[-1], 2),
        "stddev_ms": round(statistics.pstdev(times), 2),
    }


def collect_network_quality() -> dict:
    proc = subprocess.run(["networkQuality", "-c", "-s"], capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {}
    return json.loads(proc.stdout)


def run_probe(external_host: str = "1.1.1.1", ping_count: int = 25) -> dict:
    gw = default_gateway()
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "wifi": collect_corewlan(),
        "gateway_ping": collect_ping_stats(gw, count=ping_count) if gw else {},
        "external_ping": collect_ping_stats(external_host, count=ping_count),
        "network_quality": collect_network_quality(),
    }
