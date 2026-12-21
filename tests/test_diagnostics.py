from wavemap.diagnostics import analyze_snapshot, diff_snapshots


def test_flags_jitter_dfs_24ghz_and_bufferbloat() -> None:
    snap = {
        "wifi": {
            "channel": 40,
            "band": 2,
            "width": 4,
            "nearby_channels": {"band=1:ch=7:w=1": 2},
        },
        "gateway_ping": {"p95_ms": 42.0},
        "network_quality": {"base_rtt": 30.0, "dl_responsiveness": 250.0},
    }
    cats = {f["category"] for f in analyze_snapshot(snap)}
    assert cats == {"wifi_jitter", "dfs_width", "adjacent_channel_24ghz", "wan_bufferbloat"}


def test_diff_snapshots() -> None:
    before = {"gateway_ping": {"p95_ms": 40.0}, "wifi": {"tx_rate_mbps": 648.0}}
    after = {"gateway_ping": {"p95_ms": 6.0}, "wifi": {"tx_rate_mbps": 1200.0}}
    d = diff_snapshots(before, after)
    assert d["gateway_p95_ms"]["delta"] == -34.0
    assert d["tx_rate_mbps"]["delta"] == 552.0
