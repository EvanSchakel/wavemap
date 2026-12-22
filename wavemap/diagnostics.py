from __future__ import annotations


def analyze_snapshot(snap: dict) -> list[dict]:
    findings: list[dict] = []
    wifi = snap.get("wifi", {})
    gw = snap.get("gateway_ping", {})
    nq = snap.get("network_quality", {})

    # 1. Local Wi-Fi jitter check
    gw_p95 = gw.get("p95_ms")
    if isinstance(gw_p95, (int, float)) and gw_p95 > 15.0:
        findings.append({
            "severity": "HIGH",
            "category": "wifi_jitter",
            "message": f"Gateway p95 latency is {gw_p95:.1f} ms (> 15 ms threshold); check channel width, DFS overlap, or Ethernet.",
        })

    # 2. Low-SNR dead-zone check
    snr = wifi.get("snr_db")
    if isinstance(snr, (int, float)) and snr < 25.0:
        severity = "HIGH" if snr < 15.0 else "MEDIUM"
        findings.append({
            "severity": severity,
            "category": "low_snr",
            "message": f"Wi-Fi SNR is {snr:.1f} dB (< 25 dB target); expect rate drops or retransmissions in this spot.",
        })

    # 3. 6 GHz weak-signal range check (band=3)
    rssi = wifi.get("rssi_dbm")
    if wifi.get("band") == 3 and isinstance(rssi, (int, float)) and rssi < -72.0:
        findings.append({
            "severity": "MEDIUM",
            "category": "weak_6ghz",
            "message": f"6 GHz RSSI is {rssi:.1f} dBm (< -72 dBm); walls attenuate 6 GHz heavily—compare against 5 GHz here.",
        })

    # 4. 5 GHz 160 MHz DFS crossing check (band=2, width=4)
    if wifi.get("band") == 2 and wifi.get("width") == 4:
        findings.append({
            "severity": "MEDIUM",
            "category": "dfs_width",
            "message": f"5 GHz channel {wifi.get('channel')} is using 160 MHz width, which spans DFS channels; test 80 MHz non-DFS (Ch 149-161) or 6 GHz.",
        })

    # 5. 2.4 GHz non-standard channel check (channels other than 1, 6, 11)
    nearby = wifi.get("nearby_channels", {})
    bad_24 = [k for k in nearby if k.startswith("band=1:") and not any(f":ch={c}:" in k for c in (1, 6, 11))]
    if bad_24:
        findings.append({
            "severity": "LOW",
            "category": "adjacent_channel_24ghz",
            "message": f"2.4 GHz AP(s) detected on overlapping non-1/6/11 channels ({', '.join(bad_24)}).",
        })

    # 6. WAN bufferbloat check (loaded RTT vs base RTT)
    base_rtt = nq.get("base_rtt")
    dl_rpm = nq.get("dl_responsiveness") or nq.get("responsiveness")
    if isinstance(base_rtt, (int, float)) and isinstance(dl_rpm, (int, float)) and dl_rpm > 0:
        loaded_ms = 60000.0 / dl_rpm
        if loaded_ms - base_rtt > 80.0:
            findings.append({
                "severity": "HIGH",
                "category": "wan_bufferbloat",
                "message": f"Loaded latency (~{loaded_ms:.0f} ms) exceeds idle RTT ({base_rtt:.0f} ms) by > 80 ms; test QoS/SQM.",
            })

    return findings


def _num_diff(b: float | int | None, a: float | int | None) -> dict:
    delta = round(a - b, 2) if (isinstance(b, (int, float)) and isinstance(a, (int, float))) else None
    return {"before": b, "after": a, "delta": delta}


def diff_snapshots(before: dict, after: dict) -> dict:
    bw = before.get("wifi", {})
    aw = after.get("wifi", {})
    return {
        "gateway_p95_ms": _num_diff(
            before.get("gateway_ping", {}).get("p95_ms"),
            after.get("gateway_ping", {}).get("p95_ms"),
        ),
        "tx_rate_mbps": _num_diff(bw.get("tx_rate_mbps"), aw.get("tx_rate_mbps")),
        "rssi_dbm": _num_diff(bw.get("rssi_dbm"), aw.get("rssi_dbm")),
        "snr_db": _num_diff(bw.get("snr_db"), aw.get("snr_db")),
        "band": {"before": bw.get("band"), "after": aw.get("band")},
    }
