from __future__ import annotations

import hashlib
import json
import re
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BAND_LABELS = {1: "2.4GHz", 2: "5GHz", 3: "6GHz"}

SWIFT_COREWLAN = r"""
import CoreWLAN
import Foundation

let args = CommandLine.arguments
var samples = 1
var doScan = true
var ssids: [String] = []
var i = 1
while i < args.count {
    if args[i] == "--samples", i + 1 < args.count, let n = Int(args[i + 1]) {
        samples = max(1, n)
        i += 2
    } else if args[i] == "--no-scan" {
        doScan = false
        i += 1
    } else if args[i] == "--ssid", i + 1 < args.count {
        ssids.append(args[i + 1])
        i += 2
    } else {
        i += 1
    }
}

let bandNames: [Int: String] = [1: "2.4GHz", 2: "5GHz", 3: "6GHz"]
var out: [String: Any] = [:]
if let iface = CWWiFiClient.shared().interface() {
    out["interface"] = iface.interfaceName ?? ""
    var rssis: [Double] = []
    var noises: [Double] = []
    var snrs: [Double] = []
    var txRates: [Double] = []

    for s in 0..<samples {
        let rssi = Double(iface.rssiValue())
        let noise = Double(iface.noiseMeasurement())
        rssis.append(rssi)
        noises.append(noise)
        snrs.append(rssi - noise)
        txRates.append(iface.transmitRate())
        if s + 1 < samples {
            Thread.sleep(forTimeInterval: 0.1)
        }
    }

    let avg: ([Double]) -> Double = { arr in
        guard !arr.isEmpty else { return 0.0 }
        return (arr.reduce(0.0, +) / Double(arr.count) * 100.0).rounded() / 100.0
    }

    let avgRssi = avg(rssis)
    let avgNoise = avg(noises)
    let avgSnr = avg(snrs)
    let avgTx = avg(txRates)

    out["samples"] = samples
    out["rssi_dbm"] = avgRssi
    out["noise_dbm"] = avgNoise
    out["snr_db"] = avgSnr
    out["tx_rate_mbps"] = avgTx

    var bands: [String: [String: Any]] = [:]
    var activeBandLabel: String? = nil
    if let ch = iface.wlanChannel() {
        out["channel"] = ch.channelNumber
        out["band"] = ch.channelBand.rawValue
        out["width"] = ch.channelWidth.rawValue
        if let lbl = bandNames[ch.channelBand.rawValue] {
            activeBandLabel = lbl
            bands[lbl] = [
                "rssi_dbm": avgRssi,
                "noise_dbm": avgNoise,
                "snr_db": avgSnr,
                "channel": ch.channelNumber,
                "width": ch.channelWidth.rawValue,
                "source": "active",
            ]
        }
    }

    if doScan {
        var allNets: [CWNetwork] = []
        if ssids.isEmpty {
            if let nets = try? iface.scanForNetworks(withName: nil) {
                allNets.append(contentsOf: nets)
            }
        } else {
            for name in ssids {
                if let nets = try? iface.scanForNetworks(withName: name) {
                    allNets.append(contentsOf: nets)
                }
            }
        }

        var counts: [String: Int] = [:]
        for n in allNets {
            if let c = n.wlanChannel {
                let k = "band=\(c.channelBand.rawValue):ch=\(c.channelNumber):w=\(c.channelWidth.rawValue)"
                counts[k, default: 0] += 1
                if let lbl = bandNames[c.channelBand.rawValue], lbl != activeBandLabel {
                    let r = Double(n.rssiValue)
                    let ns = Double(n.noiseMeasurement)
                    let prev = bands[lbl]?["rssi_dbm"] as? Double
                    if prev == nil || r > prev! {
                        bands[lbl] = [
                            "rssi_dbm": r,
                            "noise_dbm": ns,
                            "snr_db": r - ns,
                            "channel": c.channelNumber,
                            "width": c.channelWidth.rawValue,
                            "source": ssids.isEmpty ? "scan_strongest" : "scan_ssid",
                        ]
                    }
                }
            }
        }
        out["nearby_ap_count"] = allNets.count
        out["nearby_channels"] = counts
    }
    out["bands"] = bands
}
if let data = try? JSONSerialization.data(withJSONObject: out, options: []),
   let str = String(data: data, encoding: .utf8) {
    print(str)
}
"""


def _compiled_helper_path() -> Path | None:
    cache_dir = Path.home() / ".cache" / "wavemap"
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(SWIFT_COREWLAN.encode("utf-8")).hexdigest()[:12]
    bin_path = cache_dir / f"corewlan_helper_{digest}"
    if bin_path.exists():
        return bin_path
    src_path = cache_dir / f"corewlan_helper_{digest}.swift"
    src_path.write_text(SWIFT_COREWLAN, encoding="utf-8")
    proc = subprocess.run(
        ["swiftc", "-O", str(src_path), "-o", str(bin_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0 and bin_path.exists():
        return bin_path
    return None


def collect_corewlan(samples: int = 1, scan: bool = True, ssids: list[str] | None = None) -> dict:
    cli_args: list[str] = ["--samples", str(max(1, samples))]
    if not scan:
        cli_args.append("--no-scan")
    for s in ssids or []:
        cli_args.extend(["--ssid", s])

    helper = _compiled_helper_path()
    if helper is not None:
        cmd = [str(helper), *cli_args]
    else:
        cmd = ["swift", "-e", SWIFT_COREWLAN, "--", *cli_args]

    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout.strip() or "{}")
    if "band" in data:
        data["band_label"] = BAND_LABELS.get(data["band"], f"band-{data['band']}")
    return data


def default_gateway() -> str | None:
    proc = subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True, check=False)
    m = re.search(r"gateway:\s+(\S+)", proc.stdout)
    return m.group(1) if m else None


def collect_ping_stats(host: str, count: int = 25) -> dict:
    if count <= 0:
        return {}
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


def run_fast_probe(samples: int = 3, ping_count: int = 3, scan: bool = True, ssids: list[str] | None = None) -> dict:
    gw = default_gateway()
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "fast",
        "wifi": collect_corewlan(samples=samples, scan=scan, ssids=ssids),
        "gateway_ping": collect_ping_stats(gw, count=ping_count) if (gw and ping_count > 0) else {},
    }


def run_probe(external_host: str = "1.1.1.1", ping_count: int = 25, ssids: list[str] | None = None) -> dict:
    gw = default_gateway()
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "full",
        "wifi": collect_corewlan(samples=3, scan=True, ssids=ssids),
        "gateway_ping": collect_ping_stats(gw, count=ping_count) if gw else {},
        "external_ping": collect_ping_stats(external_host, count=ping_count),
        "network_quality": collect_network_quality(),
    }
