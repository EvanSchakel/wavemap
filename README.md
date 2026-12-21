# wavemap

macOS Wi-Fi RF diagnostics, bufferbloat analysis, and floor-plan site survey CLI.

## What It Does
- Reads live macOS `CoreWLAN` link metrics (RSSI, noise floor, SNR, Tx rate, channel, band, channel width) and nearby AP channel counts
- Measures local gateway and external ping jitter (`min`, `avg`, `p95`, `max`, `stddev`)
- Runs Apple's `networkQuality -c -s` to separate idle latency from loaded downlink/uplink bufferbloat
- Flags common root causes: 2.4 GHz adjacent-channel overlap, 5 GHz 160 MHz DFS channel crossing, local Wi-Fi jitter, and WAN bufferbloat
- Compares before/after tuning snapshots with `wavemap diff`

## Quick Start (macOS)
```bash
pip install -e ".[dev]"
wavemap probe --out baseline.json
wavemap diff baseline.json after_tuning.json
```

## Roadmap
- Phase 1: CLI collector, automated root-cause diagnostics, and before/after diffing
- Phase 2: 2D floor-plan RBF interpolation heatmaps (`scipy` + `matplotlib`)
- Phase 3: Optional ESP32-C6 Wi-Fi CSI UDP/MQTT presence overlay
