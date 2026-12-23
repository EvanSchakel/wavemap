# Inside the house experiment

![Cutaway showing the modeled pulse](media/section.png)

## Data guide

All distances use metres in a local, Z-up frame. The coordinate origin is arbitrary. No geographic transform is provided.

| File under [data](data) | Contents |
| --- | --- |
| [survey.csv](data/survey.csv) | Rounded positions, received signal strength and noise in dBm, SNR in dB, and the per-band fit flags. Empty cells are missing observations. Rows are sorted by position. |
| [matched-readings.csv](data/matched-readings.csv) | Unique nearest pairs on adjacent levels within 0.85 m horizontally. Change is upper minus lower. |
| [simulation-comparisons.csv](data/simulation-comparisons.csv) | Two floor planes per run, with stair flow, reference changes and held-out errors. |
| [changes-at-survey-locations.csv](data/changes-at-survey-locations.csv) | Differences after replacing simple vehicle obstacles and adding nearby site details. |
| [finish-comparison.csv](data/finish-comparison.csv) | Approximate room groups. The sample sizes are too small to rank floor finishes. |
| model.json, metrics.json | Geometry, masks, tile medians, encoded map grids, time histories and validation summaries. |
| field0–2.zlib, curve0–2.json | Volumes and level peaks in ascending band order. |
| medium.zlib | Material indices for the solver. |

The inclusion flags reject missing RSSI, unreliable tracking and pose mismatches above 0.27 s. Repeated cached scans are skipped. A 0.6 m square contributes one median. “Above” means within 2 m of the source axis. “Near” means within 1.25 m of the stair opening. These groups have different distances and wall counts. Matched-peer comparisons control for those two factors approximately.

The single source drives a tapered three-cycle pulse. Each run advances 896 steps on a 304 × 352 × 216 grid with 5 cm cells. Modeled wavelengths are 67.5, 51.3 and 43.2 cm. The model approximates obstacles with different wave speeds and damping. It omits polarization, detailed antenna patterns and the actual hidden construction.

Vertical flow uses the negative product of temporal and vertical derivatives just above each deck. Upward and downward contributions accumulate separately. Interference can change the sign. The stair share depends heavily on the assumed deck losses. It is not a measured route probability.

Case 0 has both openings. Cases 1, 2 and 3 seal the lower, upper and both openings. Cases 4 and 8 reduce and increase both deck losses. Cases 7 and 11 add closed stairs to those two variants. Cases 20 and 24 change only the lower deck. Cases 36 and 40 change only the upper deck. CSV changes are scenario minus baseline. The viewer's Stair effect map reverses the sign to show the benefit of leaving an opening open.

A robust fit maps log simulated energy to measured strength. Five folds withhold groups of 2 m horizontal blocks across levels. This tests the spatial strength estimate only. No phase or arrival-direction measurements were available.

## Rebuild the viewer and Blender file

Run from the repository root. The browser build uses Node, esbuild and Three.js. The Blender build was tested with Blender 5.3.1 and uses its bundled Python and OpenVDB. Run the Blender command in a fresh output directory if you already have a WaveMap folder you want to keep.

```bash
npm ci --prefix house/viewer
node house/viewer/build.mjs
blender -b --factory-startup --python-exit-code 1 -P house/build_blender.py
```

Open `house/viewer/WaveMap.html` or `build/WaveMap/WaveMap.blend`. The first Blender scene plays 112 frames per band, starting on frames 1, 113 and 225.

## Rerun one simulation

This example uses Apple clang and libdispatch on macOS. Execute from the repository root. The first argument selects band 0, 1 or 2. The second selects the case.

```bash
mkdir -p build
clang++ -std=c++17 -O3 -ffast-math -fblocks house/solver/pulse.cpp -o build/pulse
cd build
python3 -c "import pathlib,zlib; p=pathlib.Path; p('medium.raw').write_bytes(zlib.decompress(p('../house/data/medium.zlib').read_bytes()))"
./pulse 1 0
```

The raw medium is uint8 in Z, Y, X order, with X fastest. The solver writes native float32. The case-0 pulse file has shape (112, 60, 100, 88). The raw summary concatenates total energy (60, 100, 88), plane flows (2, 2, 352, 304) and time histories (112, 2, 2, 2). Each field file in the repository contains zlib-compressed uint8 with the pulse shape, masked and smoothed for display, sampled every 15 cm from (−4.8, −6.6, −2.85). A nonzero value v represents 2v − 100 dB. Zero marks the display floor or excluded space.
