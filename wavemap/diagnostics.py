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

    # 2. 5 GHz 160 MHz DFS crossing check (band=2, width=4)
    if wifi.get("band") == 2 and wifi.get("width") == 4:
        findings.append({
            "severity": "MEDIUM",
            "category": "dfs_width",
            "message": f"5 GHz channel {wifi.get('channel')} is using 160 MHz width, which spans DFS channels; test 80 MHz non-DFS (Ch 149-161) or 6 GHz.",
        })

    # 3. 2.4 GHz non-standard channel check (channels other than 1, 6, 11)
    nearby = wifi.get("nearby_channels", {})
    bad_24 = [k for k in nearby if k.startswith("band=1:") and not any(f":ch={c}:" in k for c in (1, 6, 11))]
    if bad_24:
        findings.append({
            "severity": "LOW",
            "category": "adjacent_channel_24ghz",
            "message": f"2.4 GHz AP(s) detected on overlapping non-1/6/11 channels ({', '.join(bad_24)}).",
        })

    # 4. WAN bufferbloat check (loaded RTT vs base RTT)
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


def diff_snapshots(before: dict, after: dict) -> dict:
    b_gw = before.get("gateway_ping", {}).get("p95_ms")
    a_gw = after.get("gateway_ping", {}).get("p95_ms")
    b_tx = before.get("wifi", {}).get("tx_rate_mbps")
    a_tx = after.get("wifi", {}).get("tx_rate_mbps")
    return {
        "gateway_p95_ms": {"before": b_gw, "after": a_gw, "delta": round(a_gw - b_gw, 2) if (b_gw is not None and a_gw is not None) else None},
        "tx_rate_mbps": {"before": b_tx, "after": a_tx, "delta": round(a_tx - b_tx, 2) if (b_tx is not None and a_tx is not None) else None},
    }
