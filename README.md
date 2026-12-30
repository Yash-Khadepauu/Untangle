# Untangle

**Ghost-net lead mapping, 5-day reverse drift, jetty-aware dispatch, and circular recovery planning for Goa's coast.**

> **Early Prototype Notice (Goa Buildathon '27):** This repository contains our Round 1 data-feasibility prototype, research blueprint, pitch deck, and demo video — a small slice of the full workflow built to validate live open data. Ocean currents, wind, waves, tides, coastline geometry, and marine biodiversity points come from live feeds; modeled loss priors and ₹/kg recovery figures are clearly labeled estimates, **not confirmed ghost-net sightings**. Core production engineering starts fresh during the 36-hour hackathon sprint.

---

## Why Goa?

Since 2024, **15.8 tonnes** of ghost fishing nets have been recovered from Goa's waters (TREE Foundation, Indian Coast Guard, Eicher Group Foundation), with an estimated **5+ tonnes** still remaining (*O Heraldo*, Dec 2026). Along the Velsao–Varca–Mobor corridor, surveys documented **61.2%** of Goa's surveyed marine mammal strandings (101 of 167; multi-threat total).

## Demo Video & Deck

- **91s All-Light-Mode Pitch Video:** [demo-video/untangle_goa_buildathon_27_light.mp4](demo-video/untangle_goa_buildathon_27_light.mp4) (`1920×1080`, `30 fps`, H.264 `yuv420p`, `-16.0 LUFS`)
- **Video Contact Sheet:** [demo-video/contact-sheet.png](demo-video/contact-sheet.png)
- **Round 1 Pitch Deck (10 Slides):** [docs/Untangle_Goa_Buildathon_27.pptx](docs/Untangle_Goa_Buildathon_27.pptx)
- **Deep Research Blueprint:** [docs/ghost_net_research_blueprint.md](docs/ghost_net_research_blueprint.md)

## Repository Structure

```text
Untangle/
├── app/                         # Interactive Daylight / Night Watch web prototype
│   ├── index.html               # Single-file interactive operations & map app
│   ├── serve.mjs                # Zero-dependency Node static server (127.0.0.1:8080)
│   ├── data/                    # Live Goa open-data snapshots + simulation output
│   └── scripts/                 # Data fetcher, physics simulator, & headless QA tools
├── docs/                        # Research, PPTX deck, builder & Retina screenshots
│   ├── ghost_net_research_blueprint.md
│   ├── Untangle_Goa_Buildathon_27.pptx
│   ├── build_ppt.py
│   └── screenshots/light/       # 8 exported 2560×1440 Light Mode views
└── demo-video/                  # Final 30 fps demo video, subs, raw VO & build pipeline
    ├── untangle_goa_buildathon_27_light.mp4
    ├── contact-sheet.png
    ├── subtitles.ass
    ├── timings.json
    ├── audio/                   # Intro.mp3 + ElevenLabs.mp3 voiceover sources
    └── scripts/                 # stitch_audio.py, capture_light_master.mjs, render_final.py
```

## Quick Start

### 1. Run the Interactive Web App

Requires **Node.js 20+**.

```bash
node app/serve.mjs
```

Open `http://127.0.0.1:8080/` in your browser.

**Highlights:**
- **Find Nets Today:** Live Open-Meteo current/wind/wave vectors, jetty & vessel dispatch (`Cutbona`, `Malim`, `Vasco`, `Chapora`, `Betul`, `Talpona`), fuel & ETA estimates, and 1-tap WhatsApp crew brief.
- **Trace Back 5 Days:** Ocean-only reverse particle hindcast (e.g., Velsao–Mobor stranding cluster) masked strictly against OSM coastline geometry.
- **Delay Impact:** Interactive `12h → 60d` curve showing floating % drop, diver multiplier, and CSR funding gap as biofouling overtakes washed PA6 nylon value.
- **Report, Log & Validate:** Anonymous net loss reporting, recovery log with CSV export & CSR summary, plus live **IOC Mormugao (`marm`, GLOSS 281)** tide gauge validation.

### 2. Re-run the Physics Simulation

Requires Python 3.10+ with `numpy` and `matplotlib` (plus `requests` for refreshing live data):

```bash
# Refresh live Open-Meteo, IOC tide, OBIS biodiversity & OSM coastline feeds (optional)
python app/scripts/fetch_live_data.py

# Run bi-directional forward/hindcast simulation -> app/data/sim_output.json
python app/scripts/simulate_goa.py
```

### 3. Rebuild the Pitch Deck

Requires `python-pptx`:

```bash
python docs/build_ppt.py
```

### 4. Re-run UI Verification

Requires local Chrome and running server (or standalone `verify_ui.mjs`):

```bash
node app/scripts/verify_ui.mjs
```

### 5. Rebuild the 30 fps Demo Video (Optional)

Requires `ffmpeg`, Python (`numpy`), Node.js 24+, and local Chrome:

```bash
python demo-video/scripts/stitch_audio.py
node demo-video/scripts/capture_light_master.mjs --part=A --port=9625
node demo-video/scripts/capture_light_master.mjs --part=B --port=9626
# Concat _partA.mp4 + _partB.mp4 -> untangle_light_raw.mp4, then:
python demo-video/scripts/render_final.py
```

## Live Open-Data Sources

- **Open-Meteo Marine & Weather API** — hourly ocean currents, wind, wave height (Goa + Malvan grid)
- **IOC Sea Level Station Monitoring Facility (`marm`, GLOSS 281)** — observed Mormugao tide gauge readings
- **OBIS v3** — Goa marine biodiversity occurrence records (`19,051` records in bbox)
- **OpenStreetMap Overpass API** — stitched Goa & Malvan mainland/island coastline geometry

## Roadmap (Post-36h Sprint)

1. WhatsApp bot for voice/photo fisherman net-loss reports
2. Sentinel-1 SAR radar monitoring for monsoon-season slicks
3. QR net-lot tags tied into Goa DoF's 50% Gill Net subsidy invoices
4. Coastal SHG wash/sort hubs feeding PA6 nylon recyclers

---

Built for **Goa Buildathon '27**.
