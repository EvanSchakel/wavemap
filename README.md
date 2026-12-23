# WaveMap

**How does Wi-Fi get upstairs?**

I wanted to know whether a signal from the basement would take the stairs or go straight through the floor. So I walked around the house collecting readings, lined them up with room scans, and built a little simulator to try both ideas.

![A single simulated pulse moving through a cutaway of the house](house/media/pulse.gif)

[**Download the interactive viewer**](https://github.com/EvanSchakel/wavemap/releases/download/house-v1/WaveMap.html) · [Watch the 30-second tour](https://github.com/EvanSchakel/wavemap/releases/download/house-v1/WaveMap.mp4) · [Blender project](https://github.com/EvanSchakel/wavemap/releases/download/house-v1/WaveMap-Blender.zip) · [Floor-by-floor results](https://github.com/EvanSchakel/wavemap/releases/download/house-v1/Floor-by-floor.pdf)

## Try one pulse

Download the HTML file and open it locally in Chrome with WebGL 2. Everything it needs is in the file.

1. Pick **5 GHz**, switch to **Section**, and press **Send pulse**. The gold dot is the only source. The aqua outlines mark the stairs.
2. Press Space to pause. Drag the timeline back and turn on **Front only** to follow the first arrival. Turn it off to watch the tail.
3. Choose **Upstairs → Stair effect**. Click the map to place a probe, then jump to its peak. Try the same spot at 2.4 or 6 GHz.

For Blender, extract the whole ZIP and keep the `Pulse` directory next to `WaveMap.blend`. Render frame 139 with F12. The second scene shows the assembled house and surrounding lot.

## What surprised me

At 5 GHz, the main-floor readings near the point above the source were about **11 dB stronger** than the ones near the stairway. Upstairs the gap narrowed to **7 dB**.

| Survey median at 5 GHz | Above the source | Near the stairs |
| --- | ---: | ---: |
| Main floor | −44.3 dBm | −55.0 dBm |
| Upstairs | −57.3 dBm | −64.0 dBm |

In the simulation, sealing the upper opening reduced the signal near the landing by about 2.2 dB at 5 GHz and 5 dB at 6 GHz. But the open and sealed models fit the measured readings almost equally well. I wouldn't claim to know exactly which path a real packet took.

![Blender render of the assembled house and approximate street model](house/media/house.png)

## What's real and what's estimated

- **Survey** uses 4,390 band readings across 1,473 logged rows. The map shows tile medians and fills nearby gaps. The logs cannot verify that every reading came from the same radio.
- **Animation** uses a single-source, 3D scalar wave simulation. It includes reflection, transmission and interference with enlarged wavelengths, assumed material losses and a slowed clock. The displayed dB scale is relative to each pulse's peak. Use survey dBm to compare measured strength.
- **House** combines registered room geometry and modeled objects. Some heights, finishes, roof details and the outdoor layout are estimates. The public version uses simplified vehicles. The calculations use the more detailed obstacle grid.
- **Privacy** matters here. The shared dataset uses local coordinates. I left out street names, geographic coordinates, raw images, network identifiers, channel settings, timestamps and device logs.

[See the data, assumptions and build instructions](house/README.md) · [Browse the measurements](house/data/survey.csv) · [Compare the 36 simulation runs](house/data/simulation-comparisons.csv)

## Run your own survey on macOS

The original command-line tools are still here. They read CoreWLAN link metrics, measure ping jitter, run Apple's networkQuality test and compare snapshots. There are also commands for click-to-log surveys, continuous walks, OpenPlan3D pose alignment and heatmaps.

```bash
python3 -m pip install -e ".[dev]"
wavemap probe --out baseline.json
# Make a change, then take another snapshot.
wavemap probe --out after.json
wavemap diff baseline.json after.json
wavemap --help
```

Keep raw captures and diagnostic files private. If you try this in a different building, I'd love to hear which parts of the model held up and which ones fell apart.
