# Untangle

**Ghost-net lead mapping, 5-day reverse drift, jetty-aware dispatch, and circular recovery planning for Goa's coast.**

> **Early Prototype Notice (Goa Buildathon '27):** This is an early data-feasibility prototype — a small slice of the full workflow built to validate live open data. Ocean currents, wind, waves, tides, coastline geometry, and marine biodiversity points come from real feeds; modeled loss priors and ₹/kg recovery figures are labeled estimates, **not confirmed ghost-net sightings**. Core production engineering starts fresh during the 36-hour hackathon sprint.

## Repository Structure

```text
Untangle/
├── app/
│   ├── index.html               # Single-file web app (opens in Daylight Light Mode by default)
│   ├── serve.mjs                # Zero-dependency Node static server (127.0.0.1:8080)
│   ├── data/                    # Live Goa open-data snapshots + simulation output
│   │   ├── goa_coastline.geojson
│   │   ├── goa_hotspots.json
│   │   ├── ioc_marm_tide.json
│   │   ├── obis_goa.json
│   │   ├── open_meteo_grid.json
│   │   └── sim_output.json
│   └── scripts/
│       ├── fetch_live_data.py   # Refresh Open-Meteo, IOC tide, OBIS & OSM feeds
│       ├── simulate_goa.py      # Bi-directional drift & 5-day ocean-only hindcast
│       └── verify_ui.mjs        # Headless Chrome UI smoke test
├── .gitignore
└── README.md
```

## Run the App

Requires **Node.js 20+**.

```bash
node app/serve.mjs
```

Open `http://127.0.0.1:8080/`. The app opens in **Daylight Chart (Light Mode)** by default; press **`T`** or click the moon icon to toggle **Night Watch (Dark Mode)**.

### Features
- **Find Nets Today:** Live Open-Meteo current/wind/wave vectors, jetty & vessel dispatch (`Cutbona`, `Malim`, `Vasco`, `Chapora`, `Betul`, `Talpona`), fuel & ETA estimates, and 1-tap WhatsApp crew brief.
- **Trace Back 5 Days:** Ocean-only reverse particle hindcast (e.g., Velsao–Mobor stranding cluster) masked strictly against OSM coastline geometry.
- **Delay Impact:** Interactive `12h → 60d` curve showing floating % drop, diver multiplier, and CSR funding gap as biofouling overtakes washed PA6 nylon value.
- **Report, Log & Validate:** Anonymous net loss reporting, recovery log with CSV export & CSR summary, plus live **IOC Mormugao (`marm`, GLOSS 281)** tide gauge validation.

## Refresh Data & Re-run Simulation (Optional)

Requires Python 3.10+ with `numpy` and `matplotlib` (plus `requests` for `fetch_live_data.py`):

```bash
python app/scripts/fetch_live_data.py
python app/scripts/simulate_goa.py
```

## Smoke Test

Requires local Google Chrome and Node.js 22+:

```bash
node app/scripts/verify_ui.mjs
```

## Open-Data Sources

- **Open-Meteo Marine & Weather API** — hourly ocean currents, wind, and wave height
- **IOC Sea Level Station Monitoring Facility (`marm`, GLOSS 281)** — observed Mormugao tide gauge
- **OBIS v3** — Goa marine biodiversity occurrence records (`19,051` records in bbox)
- **OpenStreetMap Overpass API** — stitched Goa & Malvan mainland/island coastline geometry

---

Built for **Goa Buildathon '27**.
