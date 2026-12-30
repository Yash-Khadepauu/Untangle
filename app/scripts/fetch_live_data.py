"""
Fetch real, live, public, no-auth ocean, tide, biodiversity, coastline, and
verified hotspot reference data for the Goa + Malvan Konkan corridor
(14.80 N - 16.15 N, 73.20 E - 74.15 E).

Outputs written to c:\\Users\\the pau\\Desktop\\goa\\poc\\data\\:
  1. open_meteo_grid.json    - Open-Meteo Marine + Weather hourly grid (5d past + 3d forecast)
  2. ioc_marm_tide.json      - IOC Mormugao tide gauge (code=marm, GLOSS 281), 10-min resampled
  3. obis_goa.json           - OBIS v3 marine occurrence counts + vulnerable taxa + broad sample
  4. goa_coastline.geojson   - Clipped & stitched OSM coastline polygons/lines (NE 10m fallback)
  5. goa_hotspots.json       - Cited Goa + Malvan reference sites (verified public coordinates)

No fabricated or interpolated data is invented for missing/land cells.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import requests

OUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "GoaGhostNetPoC/1.0 (Konkan coastal research prototype)",
    "Accept": "application/json",
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def get_with_retry(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    method: str = "GET",
    data: dict[str, Any] | None = None,
    timeout: int = 40,
    retries: int = 3,
    backoff: float = 1.5,
) -> requests.Response:
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            if method == "POST":
                resp = SESSION.post(url, data=data, timeout=timeout)
            else:
                resp = SESSION.get(url, params=params, timeout=timeout)
            if resp.status_code in (429, 502, 503, 504):
                raise requests.HTTPError(
                    f"Transient HTTP {resp.status_code}: {resp.text[:200]}", response=resp
                )
            resp.raise_for_status()
            return resp
        except Exception as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(backoff * attempt)
    raise RuntimeError(f"Failed {method} {url} after {retries} attempts: {last_exc}")


def write_compact_json(path: Path, obj: Any, *, indent: int | None = None) -> int:
    text = json.dumps(obj, separators=(",", ":") if indent is None else None, indent=indent)
    path.write_text(text, encoding="utf-8")
    return path.stat().st_size


def r_opt(val: Any, ndigits: int) -> float | None:
    if val is None:
        return None
    if isinstance(val, (int, float)) and not math.isnan(val):
        return round(float(val), ndigits)
    return None


def safe_stats(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"count": 0, "min": None, "max": None, "mean": None}
    return {
        "count": len(vals),
        "min": round(min(vals), 4),
        "max": round(max(vals), 4),
        "mean": round(sum(vals) / len(vals), 4),
    }


# ---------------------------------------------------------------------------
# 1. Open-Meteo Marine + Weather Grid
# ---------------------------------------------------------------------------
def fetch_open_meteo_grid() -> dict[str, Any]:
    print("\n[1/5] Fetching Open-Meteo Marine + Weather grid...")
    # Regular grid: lat 14.85..16.10 step 0.125 (11 pts) x lon 73.25..74.00 step 0.125 (7 pts)
    lats = [round(14.85 + i * 0.125, 4) for i in range(11)]
    lons = [round(73.25 + j * 0.125, 4) for j in range(7)]
    points = [(lat, lon) for lat in lats for lon in lons]

    marine_vars = [
        "ocean_current_velocity",
        "ocean_current_direction",
        "wave_height",
        "wave_direction",
        "wave_period",
        "sea_level_height_msl",
    ]
    weather_vars = [
        "wind_speed_10m",
        "wind_direction_10m",
        "wind_gusts_10m",
    ]

    chunk_size = 20  # polite batch size keeping URLs short
    marine_results: list[dict[str, Any]] = []
    weather_results: list[dict[str, Any]] = []
    marine_units: dict[str, str] = {}
    weather_units: dict[str, str] = {}
    times: list[str] = []

    for start in range(0, len(points), chunk_size):
        chunk = points[start : start + chunk_size]
        lat_str = ",".join(str(p[0]) for p in chunk)
        lon_str = ",".join(str(p[1]) for p in chunk)

        rm = get_with_retry(
            "https://marine-api.open-meteo.com/v1/marine",
            params={
                "latitude": lat_str,
                "longitude": lon_str,
                "hourly": ",".join(marine_vars),
                "past_days": 5,
                "forecast_days": 3,
                "cell_selection": "sea",
                "timezone": "UTC",
                "wind_speed_unit": "ms",
            },
            timeout=45,
        )
        m_json = rm.json()
        if isinstance(m_json, dict):
            m_json = [m_json]
        marine_results.extend(m_json)
        if not marine_units and m_json:
            marine_units = m_json[0].get("hourly_units", {})
        if not times and m_json:
            times = m_json[0].get("hourly", {}).get("time", [])

        rw = get_with_retry(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat_str,
                "longitude": lon_str,
                "hourly": ",".join(weather_vars),
                "past_days": 5,
                "forecast_days": 3,
                "timezone": "UTC",
                "wind_speed_unit": "ms",
            },
            timeout=45,
        )
        w_json = rw.json()
        if isinstance(w_json, dict):
            w_json = [w_json]
        weather_results.extend(w_json)
        if not weather_units and w_json:
            weather_units = w_json[0].get("hourly_units", {})

        time.sleep(0.4)

    if len(marine_results) != len(points) or len(weather_results) != len(points):
        raise RuntimeError(
            f"Unexpected Open-Meteo batch length: marine={len(marine_results)}, "
            f"weather={len(weather_results)}, expected={len(points)}"
        )

    # Detect and normalize velocity units to m/s if Open-Meteo ever returned km/h
    def vel_scale(unit: str | None) -> float:
        if not unit:
            return 1.0
        u = unit.lower()
        if u in ("km/h", "kmh"):
            return 1.0 / 3.6
        if u in ("kn", "knots", "kt"):
            return 0.514444
        return 1.0

    oc_scale = vel_scale(marine_units.get("ocean_current_velocity"))
    ws_scale = vel_scale(weather_units.get("wind_speed_10m"))
    wg_scale = vel_scale(weather_units.get("wind_gusts_10m"))

    def scale_list(arr: list[Any], factor: float, ndigits: int) -> list[float | None]:
        out: list[float | None] = []
        for v in arr:
            if v is None:
                out.append(None)
            else:
                out.append(round(float(v) * factor, ndigits))
        return out

    cells: list[dict[str, Any]] = []
    valid_marine_cells = 0
    land_or_null_cells = 0
    stats_acc: dict[str, list[float]] = defaultdict(list)

    for (req_lat, req_lon), m, w in zip(points, marine_results, weather_results):
        mh = m.get("hourly", {})
        wh = w.get("hourly", {})
        if mh.get("time") != times or wh.get("time") != times:
            raise RuntimeError(f"Mismatched hourly time axis at ({req_lat}, {req_lon})")

        oc_v = scale_list(mh.get("ocean_current_velocity", []), oc_scale, 3)
        oc_d = [r_opt(x, 1) for x in mh.get("ocean_current_direction", [])]
        wv_h = [r_opt(x, 3) for x in mh.get("wave_height", [])]
        wv_d = [r_opt(x, 1) for x in mh.get("wave_direction", [])]
        wv_p = [r_opt(x, 2) for x in mh.get("wave_period", [])]
        sl_m = [r_opt(x, 3) for x in mh.get("sea_level_height_msl", [])]
        ws = scale_list(wh.get("wind_speed_10m", []), ws_scale, 2)
        wd = [r_opt(x, 1) for x in wh.get("wind_direction_10m", [])]
        wg = scale_list(wh.get("wind_gusts_10m", []), wg_scale, 2)

        has_marine = any(x is not None for x in oc_v) or any(x is not None for x in wv_h)
        if has_marine:
            valid_marine_cells += 1
        else:
            land_or_null_cells += 1

        for key, arr in [
            ("ocean_current_velocity", oc_v),
            ("wave_height", wv_h),
            ("wave_period", wv_p),
            ("sea_level_height_msl", sl_m),
            ("wind_speed_10m", ws),
            ("wind_gusts_10m", wg),
        ]:
            stats_acc[key].extend(x for x in arr if x is not None)

        cells.append(
            {
                "req_lat": req_lat,
                "req_lon": req_lon,
                "marine_lat": r_opt(m.get("latitude"), 5),
                "marine_lon": r_opt(m.get("longitude"), 5),
                "weather_lat": r_opt(w.get("latitude"), 5),
                "weather_lon": r_opt(w.get("longitude"), 5),
                "has_marine_data": has_marine,
                "oc_vel": oc_v,
                "oc_dir": oc_d,
                "wave_h": wv_h,
                "wave_dir": wv_d,
                "wave_p": wv_p,
                "sea_lvl": sl_m,
                "wind_spd": ws,
                "wind_dir": wd,
                "wind_gust": wg,
            }
        )

    payload = {
        "meta": {
            "source_marine": "https://marine-api.open-meteo.com/v1/marine",
            "source_weather": "https://api.open-meteo.com/v1/forecast",
            "fetched_utc": utc_now().isoformat(),
            "cell_selection_marine": "sea",
            "timezone": "UTC",
            "past_days": 5,
            "forecast_days": 3,
            "grid_shape": {"n_lat": len(lats), "n_lon": len(lons), "total_cells": len(cells)},
            "req_lats": lats,
            "req_lons": lons,
            "marine_cells_with_data": valid_marine_cells,
            "marine_cells_all_null": land_or_null_cells,
            "original_api_units": {
                "marine": marine_units,
                "weather": weather_units,
                "note": "Open-Meteo Marine default velocity unit is km/h; requested wind_speed_unit=ms and normalized velocities to m/s.",
            },
            "stored_units": {
                "oc_vel": "m/s",
                "oc_dir": "deg (TOWARD: 0=N, 90=E; opposite of wind/wave FROM convention)",
                "wave_h": "m",
                "wave_dir": "deg (from)",
                "wave_p": "s",
                "sea_lvl": "m (MSL, includes tides)",
                "wind_spd": "m/s",
                "wind_dir": "deg (from)",
                "wind_gust": "m/s",
            },
            "time_range": {
                "count": len(times),
                "start_utc": times[0] if times else None,
                "end_utc": times[-1] if times else None,
            },
            "field_stats": {k: safe_stats(v) for k, v in stats_acc.items()},
        },
        "times": times,
        "cells": cells,
    }
    out_path = OUT_DIR / "open_meteo_grid.json"
    size = write_compact_json(out_path, payload)
    print(
        f"  Saved {out_path.name} ({size/1024:.1f} KB) | "
        f"{len(cells)} cells ({valid_marine_cells} sea, {land_or_null_cells} null/land) | "
        f"{len(times)} hourly steps [{times[0]} .. {times[-1]}]"
    )
    return {"file": str(out_path), "size_bytes": size, "meta": payload["meta"]}


# ---------------------------------------------------------------------------
# 2. IOC Mormugao Tide Gauge (marm, GLOSS 281)
# ---------------------------------------------------------------------------
def fetch_ioc_marm_tide() -> dict[str, Any]:
    print("\n[2/5] Fetching IOC Mormugao tide gauge (code=marm, GLOSS 281)...")
    now = utc_now()
    # Fetch slightly wider window (last 72h date bounds) then trim strictly to last 48h of data
    t_start_date = (now - dt.timedelta(days=3)).strftime("%Y-%m-%d")
    t_stop_date = (now + dt.timedelta(days=1)).strftime("%Y-%m-%d")

    resp = get_with_retry(
        "https://www.ioc-sealevelmonitoring.org/service.php",
        params={
            "query": "data",
            "code": "marm",
            "timestart": t_start_date,
            "timestop": t_stop_date,
            "output": "json",
        },
        timeout=30,
    )
    raw_rows = resp.json()
    if not isinstance(raw_rows, list) or not raw_rows:
        raise RuntimeError(f"IOC marm returned empty/unexpected payload for {t_start_date}..{t_stop_date}")

    sensors = Counter(r.get("sensor") for r in raw_rows)
    primary_sensor = sensors.most_common(1)[0][0]

    parsed: list[tuple[dt.datetime, float]] = []
    for r in raw_rows:
        if r.get("sensor") != primary_sensor:
            continue
        slevel = r.get("slevel")
        stime = r.get("stime")
        if slevel is None or not stime:
            continue
        ts = dt.datetime.strptime(stime, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
        parsed.append((ts, float(slevel)))

    parsed.sort(key=lambda x: x[0])
    latest_ts = parsed[-1][0]
    cutoff_48h = latest_ts - dt.timedelta(hours=48)
    window_rows = [(ts, v) for ts, v in parsed if ts >= cutoff_48h]

    # Downsample to 10-minute bins using real arithmetic mean of observations inside each bin
    bins: dict[dt.datetime, list[float]] = defaultdict(list)
    for ts, val in window_rows:
        binned_min = (ts.minute // 10) * 10
        bts = ts.replace(minute=binned_min, second=0, microsecond=0)
        bins[bts].append(val)

    bin_times = sorted(bins.keys())
    bin_means = [sum(bins[t]) / len(bins[t]) for t in bin_times]
    overall_mean = sum(bin_means) / len(bin_means)

    series = []
    for t, m in zip(bin_times, bin_means):
        series.append(
            {
                "t": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "slevel_m": round(m, 4),
                "anomaly_m": round(m - overall_mean, 4),
                "n_obs": len(bins[t]),
            }
        )

    anoms = [x["anomaly_m"] for x in series]
    slevels = [x["slevel_m"] for x in series]

    payload = {
        "meta": {
            "source": "https://www.ioc-sealevelmonitoring.org/service.php",
            "station_code": "marm",
            "station_name": "Mormugao (Marmagao), Goa, India",
            "gloss_id": 281,
            "psmsl_id": 1249,
            "lat": 15.416667,
            "lon": 73.800000,
            "coord_source": "BODC / PSMSL / IOC GLOSS 281",
            "fetched_utc": now.isoformat(),
            "requested_date_window": {"timestart": t_start_date, "timestop": t_stop_date},
            "raw_row_count_total": len(raw_rows),
            "sensors_found": dict(sensors),
            "primary_sensor_used": primary_sensor,
            "window_48h_raw_count": len(window_rows),
            "downsampled_interval_min": 10,
            "downsampled_count": len(series),
            "window_start_utc": series[0]["t"] if series else None,
            "window_end_utc": series[-1]["t"] if series else None,
            "raw_latest_utc": latest_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "mean_slevel_m": round(overall_mean, 4),
            "slevel_stats_m": safe_stats(slevels),
            "anomaly_stats_m": safe_stats(anoms),
            "units": "meters (gauge datum, anomaly = slevel - 48h mean)",
        },
        "series": series,
    }
    out_path = OUT_DIR / "ioc_marm_tide.json"
    size = write_compact_json(out_path, payload)
    print(
        f"  Saved {out_path.name} ({size/1024:.1f} KB) | sensor={primary_sensor} | "
        f"{len(window_rows)} raw -> {len(series)} 10-min bins | "
        f"range [{series[0]['t']} .. {series[-1]['t']}] | "
        f"mean={overall_mean:.3f}m, tide span={max(anoms)-min(anoms):.3f}m"
    )
    return {"file": str(out_path), "size_bytes": size, "meta": payload["meta"]}


# ---------------------------------------------------------------------------
# 3. OBIS v3 Marine Biodiversity Occurrences
# ---------------------------------------------------------------------------
def fetch_obis_goa() -> dict[str, Any]:
    print("\n[3/5] Fetching OBIS v3 occurrences for Goa + Malvan corridor...")
    bbox_wkt = "POLYGON((73.2 14.8,74.15 14.8,74.15 16.15,73.2 16.15,73.2 14.8))"
    base_url = "https://api.obis.org/v3/occurrence"

    # Total count in corridor
    r_tot = get_with_retry(base_url, params={"geometry": bbox_wkt, "size": 0}, timeout=30)
    total_all = int(r_tot.json().get("total", 0))

    # Targeted vulnerable / ecologically important taxa
    taxa_queries = [
        ("sea_turtle", "Cheloniidae", 200),
        ("cetacean", "Delphinidae", 200),
        ("cetacean", "Phocoenidae", 100),
        ("coral", "Scleractinia", 300),
        ("elasmobranch", "Elasmobranchii", 300),
    ]
    # Additional count-only sanity checks (reported in meta)
    extra_count_taxa = ["Lepidochelys olivacea", "Sousa", "Neophocaena", "Rhincodon typus"]
    taxon_counts: dict[str, int] = {}
    for sciname in extra_count_taxa:
        rc = get_with_retry(
            base_url,
            params={"geometry": bbox_wkt, "scientificname": sciname, "size": 0},
            timeout=25,
        )
        taxon_counts[sciname] = int(rc.json().get("total", 0))
        time.sleep(0.2)

    raw_points_count = 0
    # Deduplicate by (round(lat,4), round(lon,4), taxon, group)
    seen: set[tuple[float, float, str, str]] = set()
    points: list[list[Any]] = []
    group_raw_counts: dict[str, int] = defaultdict(int)
    group_dedup_counts: dict[str, int] = defaultdict(int)

    for group, sciname, size in taxa_queries:
        r = get_with_retry(
            base_url,
            params={
                "geometry": bbox_wkt,
                "scientificname": sciname,
                "size": size,
                "fields": "decimalLatitude,decimalLongitude,scientificName,class,order,family,eventDate",
            },
            timeout=35,
        )
        d = r.json()
        taxon_counts[sciname] = int(d.get("total", 0))
        results = d.get("results", [])
        raw_points_count += len(results)
        for rec in results:
            lat = rec.get("decimalLatitude")
            lon = rec.get("decimalLongitude")
            if lat is None or lon is None:
                continue
            lat_r = round(float(lat), 4)
            lon_r = round(float(lon), 4)
            taxon = rec.get("scientificName") or sciname
            group_raw_counts[group] += 1
            key = (lat_r, lon_r, taxon, group)
            if key in seen:
                continue
            seen.add(key)
            points.append([lat_r, lon_r, taxon, group])
            group_dedup_counts[group] += 1
        time.sleep(0.25)

    # Broad sample (size=300) of general marine occurrences
    r_gen = get_with_retry(
        base_url,
        params={
            "geometry": bbox_wkt,
            "size": 300,
            "fields": "decimalLatitude,decimalLongitude,scientificName,class,order,family",
        },
        timeout=35,
    )
    gen_results = r_gen.json().get("results", [])
    raw_points_count += len(gen_results)
    for rec in gen_results:
        lat = rec.get("decimalLatitude")
        lon = rec.get("decimalLongitude")
        if lat is None or lon is None:
            continue
        lat_r = round(float(lat), 4)
        lon_r = round(float(lon), 4)
        taxon = rec.get("scientificName") or rec.get("family") or rec.get("class") or "Unknown"
        cls = (rec.get("class") or "").strip()
        fam = (rec.get("family") or "").strip()
        ord_ = (rec.get("order") or "").strip()
        if fam in ("Cheloniidae", "Dermochelyidae"):
            grp = "sea_turtle"
        elif fam in ("Delphinidae", "Phocoenidae") or ord_ == "Cetacea":
            grp = "cetacean"
        elif ord_ == "Scleractinia":
            grp = "coral"
        elif cls == "Elasmobranchii":
            grp = "elasmobranch"
        else:
            grp = "general"
        group_raw_counts[grp] += 1
        key = (lat_r, lon_r, taxon, grp)
        if key in seen:
            continue
        seen.add(key)
        points.append([lat_r, lon_r, taxon, grp])
        group_dedup_counts[grp] += 1

    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    payload = {
        "meta": {
            "source": base_url,
            "fetched_utc": utc_now().isoformat(),
            "bbox_wkt": bbox_wkt,
            "total_corridor_records": total_all,
            "taxon_total_counts": taxon_counts,
            "fetched_records_before_dedup": raw_points_count,
            "saved_points_after_dedup": len(points),
            "dedup_rule": "(round(lat,4), round(lon,4), scientificName, group)",
            "group_counts_raw": dict(group_raw_counts),
            "group_counts_dedup": dict(group_dedup_counts),
            "point_schema": ["lat", "lon", "taxon", "group"],
            "lat_range": [min(lats), max(lats)] if lats else None,
            "lon_range": [min(lons), max(lons)] if lons else None,
        },
        "points": points,
    }
    out_path = OUT_DIR / "obis_goa.json"
    size = write_compact_json(out_path, payload)
    print(
        f"  Saved {out_path.name} ({size/1024:.1f} KB) | total OBIS={total_all} | "
        f"saved={len(points)} unique pts (from {raw_points_count} fetched) | groups={dict(group_dedup_counts)}"
    )
    return {"file": str(out_path), "size_bytes": size, "meta": payload["meta"]}


# ---------------------------------------------------------------------------
# 4. Goa + Malvan Coastline GeoJSON (OSM Overpass primary, NE 10m fallback)
# ---------------------------------------------------------------------------
def _coord_key(pt: list[float]) -> tuple[float, float]:
    return (round(pt[0], 6), round(pt[1], 6))


def _stitch_ways(ways: list[list[list[float]]]) -> list[list[list[float]]]:
    """Merge directed OSM coastline ways end-to-end (preserving land-on-left direction)."""
    remaining = [w for w in ways if len(w) >= 2]
    chains: list[list[list[float]]] = []

    while remaining:
        # Build quick lookup from start coord -> indices
        start_map: dict[tuple[float, float], list[int]] = defaultdict(list)
        end_map: dict[tuple[float, float], list[int]] = defaultdict(list)
        for idx, w in enumerate(remaining):
            start_map[_coord_key(w[0])].append(idx)
            end_map[_coord_key(w[-1])].append(idx)

        chain = list(remaining.pop(0))
        # Extend forward
        changed = True
        while changed:
            changed = False
            ck = _coord_key(chain[-1])
            for idx, w in enumerate(remaining):
                if _coord_key(w[0]) == ck:
                    chain.extend(w[1:])
                    remaining.pop(idx)
                    changed = True
                    break
        # Extend backward
        changed = True
        while changed:
            changed = False
            ck = _coord_key(chain[0])
            for idx, w in enumerate(remaining):
                if _coord_key(w[-1]) == ck:
                    chain = w[:-1] + chain
                    remaining.pop(idx)
                    changed = True
                    break
        chains.append(chain)
    return chains


def _dp_simplify(coords: list[list[float]], tol: float) -> list[list[float]]:
    """Iterative Ramer-Douglas-Peucker simplification (degrees)."""
    if len(coords) <= 2 or tol <= 0:
        return coords
    keep = [False] * len(coords)
    keep[0] = True
    keep[-1] = True
    stack = [(0, len(coords) - 1)]
    tol_sq = tol * tol
    while stack:
        a, b = stack.pop()
        if b - a <= 1:
            continue
        ax, ay = coords[a][0], coords[a][1]
        bx, by = coords[b][0], coords[b][1]
        dx, dy = bx - ax, by - ay
        denom = dx * dx + dy * dy
        max_d2 = -1.0
        max_i = -1
        for i in range(a + 1, b):
            px, py = coords[i][0], coords[i][1]
            if denom == 0.0:
                d2 = (px - ax) ** 2 + (py - ay) ** 2
            else:
                t = ((px - ax) * dx + (py - ay) * dy) / denom
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                cx, cy = ax + t * dx, ay + t * dy
                d2 = (px - cx) ** 2 + (py - cy) ** 2
            if d2 > max_d2:
                max_d2 = d2
                max_i = i
        if max_d2 > tol_sq and max_i != -1:
            keep[max_i] = True
            stack.append((a, max_i))
            stack.append((max_i, b))
    return [coords[i] for i, k in enumerate(keep) if k]


def _signed_area(ring: list[list[float]]) -> float:
    area = 0.0
    for i in range(len(ring) - 1):
        area += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
    return 0.5 * area


def _clip_line_to_bbox(
    coords: list[list[float]], xmin: float, ymin: float, xmax: float, ymax: float
) -> list[list[list[float]]]:
    """Split a polyline into contiguous segments inside the bbox."""
    segs: list[list[list[float]]] = []
    cur: list[list[float]] = []
    for lon, lat in coords:
        inside = xmin <= lon <= xmax and ymin <= lat <= ymax
        if inside:
            cur.append([round(lon, 5), round(lat, 5)])
        else:
            if len(cur) >= 2:
                segs.append(cur)
            cur = []
    if len(cur) >= 2:
        segs.append(cur)
    return segs


def _fetch_osm_coastline(bbox_s: float, bbox_w: float, bbox_n: float, bbox_e: float) -> dict[str, Any]:
    q = f'[out:json][timeout:45];way["natural"="coastline"]({bbox_s},{bbox_w},{bbox_n},{bbox_e});out geom;'
    resp = get_with_retry(
        "https://overpass-api.de/api/interpreter",
        method="POST",
        data={"data": q},
        timeout=55,
    )
    data = resp.json()
    elements = data.get("elements", [])
    raw_ways: list[list[list[float]]] = []
    for el in elements:
        geom = el.get("geometry") or []
        if len(geom) >= 2:
            raw_ways.append([[float(p["lon"]), float(p["lat"])] for p in geom])

    chains = _stitch_ways(raw_ways)
    # Identify main coastline chain (longest open chain) and closed island rings
    features: list[dict[str, Any]] = []
    tol = 0.0005  # ~55 m simplification preserves estuaries cleanly & keeps file compact

    open_chains: list[list[list[float]]] = []
    closed_islands: list[list[list[float]]] = []
    for ch in chains:
        is_closed = _coord_key(ch[0]) == _coord_key(ch[-1]) and len(ch) >= 4
        if is_closed:
            closed_islands.append(ch)
        else:
            open_chains.append(ch)

    open_chains.sort(key=len, reverse=True)
    main_poly_built = False

    # Check if longest open chain spans north<->south of corridor so we can close mainland eastwards
    if open_chains:
        mc = open_chains[0]
        mc_lats = [p[1] for p in mc]
        if min(mc_lats) <= 14.80 and max(mc_lats) >= 16.15:
            simp = _dp_simplify(mc, tol)
            simp_r = [[round(p[0], 5), round(p[1], 5)] for p in simp]
            # Orient coastline south->north so closing eastwards forms clean CCW land polygon
            if simp_r[0][1] > simp_r[-1][1]:
                simp_r = list(reversed(simp_r))
            east_edge = round(bbox_e, 4)
            # Build mainland polygon: south->north along coast, east to east_edge, south to start lat, close
            n_lat = simp_r[-1][1]
            s_lat = simp_r[0][1]
            ring = list(simp_r) + [
                [east_edge, n_lat],
                [east_edge, s_lat],
                simp_r[0],
            ]
            # Ensure GeoJSON RFC 7946 CCW outer ring
            if _signed_area(ring) < 0:
                ring.reverse()
            features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "kind": "mainland_land",
                        "name": "Konkan Coastline Mainland (Goa + Sindhudurg)",
                        "note": "Closed eastward at lon=east_edge for land-fill rendering; west boundary is raw OSM coastline (simplified tol=0.0005 deg).",
                    },
                    "geometry": {"type": "Polygon", "coordinates": [ring]},
                }
            )
            main_poly_built = True
            # Also add coastline LineString without the synthetic east closing edge for crisp stroke!
            features.append(
                {
                    "type": "Feature",
                    "properties": {"kind": "coastline", "name": "Main Coastline"},
                    "geometry": {"type": "LineString", "coordinates": simp_r},
                }
            )
        else:
            for ch in open_chains:
                simp_r = [[round(p[0], 5), round(p[1], 5)] for p in _dp_simplify(ch, tol)]
                features.append(
                    {
                        "type": "Feature",
                        "properties": {"kind": "coastline", "name": "Coastline segment"},
                        "geometry": {"type": "LineString", "coordinates": simp_r},
                    }
                )

    # Extra open fragments (e.g., partial estuary edges clipped by bbox)
    for ch in open_chains[1:] if main_poly_built else []:
        if len(ch) < 3:
            continue
        simp_r = [[round(p[0], 5), round(p[1], 5)] for p in _dp_simplify(ch, tol)]
        features.append(
            {
                "type": "Feature",
                "properties": {"kind": "coastline_fragment", "name": "Secondary coastline/estuary segment"},
                "geometry": {"type": "LineString", "coordinates": simp_r},
            }
        )

    # Closed islands/islets (Grande Island, St. George's, Sail Rock, Sindhudurg Fort islets, etc.)
    for ch in closed_islands:
        simp = _dp_simplify(ch, min(tol, 0.00025))  # keep finer detail on small islands
        if len(simp) < 4:
            simp = ch
        ring = [[round(p[0], 5), round(p[1], 5)] for p in simp]
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        if len(ring) >= 4:
            if _signed_area(ring) < 0:
                ring.reverse()
            features.append(
                {
                    "type": "Feature",
                    "properties": {"kind": "island_land", "name": "Coastal Island / Islet"},
                    "geometry": {"type": "Polygon", "coordinates": [ring]},
                }
            )

    return {
        "type": "FeatureCollection",
        "metadata": {
            "source": "OpenStreetMap Overpass API (way[natural=coastline])",
            "fetched_utc": utc_now().isoformat(),
            "query_bbox_swne": [bbox_s, bbox_w, bbox_n, bbox_e],
            "raw_osm_ways": len(raw_ways),
            "stitched_chains": len(chains),
            "open_chains": len(open_chains),
            "closed_islands": len(closed_islands),
            "mainland_polygon_built": main_poly_built,
            "simplification_tol_deg": tol,
        },
        "features": features,
    }


def _fetch_ne10m_fallback(bbox_s: float, bbox_w: float, bbox_n: float, bbox_e: float) -> dict[str, Any]:
    url = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_land.geojson"
    resp = get_with_retry(url, timeout=60)
    ne = resp.json()
    features: list[dict[str, Any]] = []
    for feat in ne.get("features", []):
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        polys = [geom["coordinates"]] if gtype == "Polygon" else geom.get("coordinates", []) if gtype == "MultiPolygon" else []
        for poly in polys:
            if not poly:
                continue
            outer = poly[0]
            xs = [p[0] for p in outer]
            ys = [p[1] for p in outer]
            if max(xs) < bbox_w or min(xs) > bbox_e or max(ys) < bbox_s or min(ys) > bbox_n:
                continue
            # Clip segments inside bbox as LineStrings (no shapely dependency needed)
            for seg in _clip_line_to_bbox(outer, bbox_w, bbox_s, bbox_e, bbox_n):
                features.append(
                    {
                        "type": "Feature",
                        "properties": {"kind": "coastline", "source": "NE 10m"},
                        "geometry": {"type": "LineString", "coordinates": seg},
                    }
                )
    return {
        "type": "FeatureCollection",
        "metadata": {
            "source": url,
            "fetched_utc": utc_now().isoformat(),
            "bbox_swne": [bbox_s, bbox_w, bbox_n, bbox_e],
            "note": "Fallback Natural Earth 10m coastline segments",
        },
        "features": features,
    }


def _count_vertices(fc: dict[str, Any]) -> tuple[int, list[float], list[float]]:
    n = 0
    xs: list[float] = []
    ys: list[float] = []
    for f in fc["features"]:
        g = f["geometry"]
        if g["type"] == "LineString":
            pts = g["coordinates"]
        elif g["type"] == "Polygon":
            pts = g["coordinates"][0]
        else:
            pts = []
        for p in pts:
            n += 1
            xs.append(p[0])
            ys.append(p[1])
    return n, [min(xs), max(xs)], [min(ys), max(ys)]


def _ascii_coastline_check(fc: dict[str, Any], hotspots: list[dict[str, Any]] | None = None) -> str:
    """Render quick ASCII land/coast check over 14.70-16.25 N, 73.20-74.20 E."""
    w, h = 44, 24
    lon_min, lon_max = 73.20, 74.20
    lat_min, lat_max = 14.70, 16.25
    grid = [["." for _ in range(w)] for _ in range(h)]

    def to_rc(lon: float, lat: float) -> tuple[int, int] | None:
        c = int((lon - lon_min) / (lon_max - lon_min) * (w - 1))
        r = int((lat_max - lat) / (lat_max - lat_min) * (h - 1))
        if 0 <= r < h and 0 <= c < w:
            return r, c
        return None

    for f in fc["features"]:
        kind = f["properties"].get("kind", "")
        g = f["geometry"]
        pts = g["coordinates"] if g["type"] == "LineString" else g["coordinates"][0]
        ch = "o" if kind == "island_land" else "#"
        for lon, lat in pts:
            if lon >= 74.18:  # skip synthetic eastern closure edge in ASCII plot
                continue
            rc = to_rc(lon, lat)
            if rc:
                grid[rc[0]][rc[1]] = ch

    if hotspots:
        for hs in hotspots:
            rc = to_rc(hs["lon"], hs["lat"])
            if rc:
                grid[rc[0]][rc[1]] = "*"

    lines = [f"  16.25N |{''.join(grid[0])}|"]
    for i in range(1, h - 1):
        lbl = f"{lat_max - i / (h - 1) * (lat_max - lat_min):6.2f} |" if i % 6 == 0 else "       |"
        lines.append(f"  {lbl}{''.join(grid[i])}|")
    lines.append(f"  14.70N |{''.join(grid[-1])}|")
    lines.append("          73.20E" + " " * (w - 14) + "74.20E")
    return "\n".join(lines)


def fetch_goa_coastline() -> tuple[dict[str, Any], dict[str, Any]]:
    print("\n[4/5] Fetching Goa + Malvan coastline GeoJSON...")
    # Query slightly wider than requested 14.6-16.3 N, 72.9-74.4 E bbox so edges extend past map viewport
    bbox_s, bbox_w, bbox_n, bbox_e = 14.60, 72.90, 16.30, 74.40
    source_used = "osm_overpass"
    try:
        fc = _fetch_osm_coastline(bbox_s, bbox_w, bbox_n, bbox_e)
        if not fc["features"]:
            raise RuntimeError("OSM Overpass returned 0 coastline features")
    except Exception as exc:
        print(f"  OSM Overpass failed ({exc}); falling back to Natural Earth 10m...")
        source_used = "natural_earth_10m"
        fc = _fetch_ne10m_fallback(bbox_s, bbox_w, bbox_n, bbox_e)

    n_verts, lon_rng, lat_rng = _count_vertices(fc)
    fc["metadata"]["total_vertices"] = n_verts
    fc["metadata"]["lon_range"] = [round(x, 5) for x in lon_rng]
    fc["metadata"]["lat_range"] = [round(x, 5) for x in lat_rng]

    out_path = OUT_DIR / "goa_coastline.geojson"
    size = write_compact_json(out_path, fc)
    print(
        f"  Saved {out_path.name} ({size/1024:.1f} KB) | source={source_used} | "
        f"features={len(fc['features'])} | vertices={n_verts} | "
        f"lon={fc['metadata']['lon_range']} lat={fc['metadata']['lat_range']}"
    )
    return {"file": str(out_path), "size_bytes": size, "meta": fc["metadata"]}, fc


# ---------------------------------------------------------------------------
# 5. Verified Goa + Malvan Reference Hotspots
# ---------------------------------------------------------------------------
def build_goa_hotspots(fc: dict[str, Any]) -> dict[str, Any]:
    print("\n[5/5] Writing verified goa_hotspots.json...")
    sites: list[dict[str, Any]] = [
        {
            "id": "grande_island_east",
            "name": "Grande Island / Ilha Grande (East Island)",
            "category": "reef_island",
            "lat": 15.3490,
            "lon": 73.7727,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "official_published",
            "source": "NCSCM/MoEFCC islet record (15°20'56.40\"N, 73°46'21.72\"E)",
            "notes": "Key coral/scuba ghost-net recovery hotspot off Mormugao peninsula; exact wreck micro-coordinates intentionally omitted.",
        },
        {
            "id": "st_georges_west",
            "name": "St. George's Island (West Grande Island / Lighthouse)",
            "category": "reef_island",
            "lat": 15.3533,
            "lon": 73.7663,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "official_published",
            "source": "NCSCM/MoEFCC islet record (15°21'11.88\"N, 73°45'58.68\"E)",
            "notes": "Western main islet of St. George's / Grande Island group, carries the Grande Island Lighthouse.",
        },
        {
            "id": "sail_rock",
            "name": "Sail Rock",
            "category": "reef_island",
            "lat": 15.3495,
            "lon": 73.7756,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "official_published",
            "source": "NCSCM/MoEFCC islet record (15°20'58.31\"N, 73°46'32.19\"E)",
            "notes": "Exposed rock islet just east/SSE of Grande Island; high wave/current snag hazard zone.",
        },
        {
            "id": "malvan_marine_sanctuary",
            "name": "Malvan Marine Sanctuary (Sindhudurg Fort core)",
            "category": "mpa",
            "lat": 16.0420,
            "lon": 73.4597,
            "bbox_swne": [16.0000, 73.4167, 16.0833, 73.5000],
            "state": "Maharashtra",
            "region": "Sindhudurg",
            "coord_precision": "official_published",
            "source": "Maharashtra Govt Notification PGS.1086/17724/F-5 (13 Apr 1987) & NCSCM Sindhudurg Fort (16°02'31.20\"N, 73°27'34.92\"E)",
            "notes": "Maharashtra's first marine sanctuary (~29.12 sq km; core ~3.2 sq km). >4,020 kg ghost nets reported recovered by Vanashakti/MPCB/FSI.",
        },
        {
            "id": "mormugao_tide_gauge",
            "name": "Mormugao Tide Gauge (IOC marm / GLOSS 281)",
            "category": "tide_gauge",
            "lat": 15.4167,
            "lon": 73.8000,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "published_gauge",
            "source": "BODC / PSMSL 1249 / IOC Sea Level Monitoring station code=marm (15°25'N, 73°48'E)",
            "notes": "Primary live sea-level/pressure gauge used in ioc_marm_tide.json.",
        },
        {
            "id": "cutbona_jetty",
            "name": "Cutbona Fishing Jetty",
            "category": "fishing_hub",
            "lat": 15.1590,
            "lon": 73.9541,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "official_published",
            "source": "Wikipedia (15°09'32.5\"N, 73°57'14.9\"E)",
            "notes": "Largest South Goa mechanized trawler hub (Sal River); major documented ghost-net accumulation hotspot.",
        },
        {
            "id": "malim_jetty",
            "name": "Malim Fishing Jetty",
            "category": "fishing_hub",
            "lat": 15.5052,
            "lon": 73.8339,
            "state": "Goa",
            "region": "North Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°30'19\"N, 73°50'02\"E)",
            "notes": "Primary North Goa mechanized trawler & purse-seiner hub (Mandovi River).",
        },
        {
            "id": "vasco_khariwada_jetty",
            "name": "Vasco / Khariwada Fishing Jetty",
            "category": "fishing_hub",
            "lat": 15.4005,
            "lon": 73.8094,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°24'02\"N, 73°48'34\"E)",
            "notes": "Congested Mormugao/Vasco trawler hub close to Grande Island waters.",
        },
        {
            "id": "chapora_jetty",
            "name": "Chapora Jetty / Estuary",
            "category": "fishing_hub",
            "lat": 15.6061,
            "lon": 73.7403,
            "state": "Goa",
            "region": "North Goa",
            "coord_precision": "approximate_centroid",
            "source": "Wikipedia (15°36'22\"N, 73°44'25\"E)",
            "notes": "North Goa trawler & artisanal hub; sandbar restricts transit to high tide.",
        },
        {
            "id": "betul_jetty",
            "name": "Betul Fishing Hub (Sal Mouth)",
            "category": "fishing_hub",
            "lat": 15.1448,
            "lon": 73.9582,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Wikipedia (15°08'41\"N, 73°57'30\"E)",
            "notes": "Sal River mouth fishing hub opposite Mobor spit.",
        },
        {
            "id": "talpona_jetty",
            "name": "Talpona Estuary / Jetty",
            "category": "fishing_hub",
            "lat": 14.9825,
            "lon": 74.0414,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (14°58'57\"N, 74°02'29\"E)",
            "notes": "Canacona fishing hub immediately north of Galgibaga turtle nesting beach.",
        },
        {
            "id": "baga_beach",
            "name": "Baga Beach",
            "category": "coastal_beach",
            "lat": 15.5569,
            "lon": 73.7516,
            "state": "Goa",
            "region": "North Goa",
            "coord_precision": "approximate_centroid",
            "source": "Beach-on-map / GeoView (15°33'28\"N, 73°45'05\"E)",
            "notes": "High-footfall North Goa beach with growing ghost-net cleanup demand.",
        },
        {
            "id": "morjim_beach",
            "name": "Morjim Beach",
            "category": "beach_nesting",
            "lat": 15.6295,
            "lon": 73.7358,
            "state": "Goa",
            "region": "North Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°37'46\"N, 73°44'09\"E)",
            "notes": "Designated Olive Ridley turtle nesting beach (Nov-Apr overlap with peak fishing).",
        },
        {
            "id": "mandrem_beach",
            "name": "Mandrem Beach",
            "category": "beach_nesting",
            "lat": 15.6601,
            "lon": 73.7137,
            "state": "Goa",
            "region": "North Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°39'36\"N, 73°42'49\"E)",
            "notes": "Designated Olive Ridley turtle nesting beach.",
        },
        {
            "id": "agonda_beach",
            "name": "Agonda Beach",
            "category": "beach_nesting",
            "lat": 15.0411,
            "lon": 73.9882,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°02'28\"N, 73°59'18\"E)",
            "notes": "Designated Olive Ridley turtle nesting beach in Canacona.",
        },
        {
            "id": "galgibaga_beach",
            "name": "Galgibaga Beach",
            "category": "beach_nesting",
            "lat": 14.9658,
            "lon": 74.0463,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (14°57'57\"N, 74°02'47\"E)",
            "notes": "Designated Olive Ridley turtle nesting beach in southern Goa.",
        },
        {
            "id": "benaulim_beach",
            "name": "Benaulim Beach",
            "category": "coastal_beach",
            "lat": 15.2533,
            "lon": 73.9200,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°15'12\"N, 73°55'12\"E)",
            "notes": "Active ramponkar union beach, O.A.S.I.S. rescue hub, and documented ghost-net cleanup hotspot.",
        },
        {
            "id": "velsao_beach",
            "name": "Velsao Beach",
            "category": "stranding_zone",
            "lat": 15.3545,
            "lon": 73.8840,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°21'16\"N, 73°53'02\"E)",
            "notes": "Northern anchor of the Velsao-Varca-Mobor marine mammal stranding zone.",
        },
        {
            "id": "varca_beach",
            "name": "Varca Beach",
            "category": "stranding_zone",
            "lat": 15.2209,
            "lon": 73.9290,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "GeoNames (15°13'15\"N, 73°55'44\"E)",
            "notes": "Central beach of the Velsao-Varca-Mobor marine mammal stranding zone.",
        },
        {
            "id": "mobor_beach",
            "name": "Mobor Beach",
            "category": "stranding_zone",
            "lat": 15.1573,
            "lon": 73.9463,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Wikipedia (15°09'26\"N, 73°56'47\"E)",
            "notes": "Southern spit anchor of the Velsao-Varca-Mobor stranding zone at Sal River mouth.",
        },
        {
            "id": "velsao_varca_mobor_zone",
            "name": "Velsao-Varca-Mobor Stranding Corridor",
            "category": "stranding_zone",
            "lat": 15.2559,
            "lon": 73.9151,
            "corridor_coords": [[15.3545, 73.8840], [15.2533, 73.9200], [15.2209, 73.9290], [15.1573, 73.9463]],
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "derived_span",
            "source": "Derived from Velsao/Benaulim/Varca/Mobor centroids; stranding count per WII baseline reported Dec 2026 (101 of 167 marine mammal strandings, Apr 2024-Dec 2025)",
            "notes": "Causal split between ghost nets, active bycatch, and vessel strikes is NOT published.",
        },
        {
            "id": "bogmalo_beach",
            "name": "Bogmalo Beach",
            "category": "coastal_beach",
            "lat": 15.3694,
            "lon": 73.8327,
            "state": "Goa",
            "region": "South Goa",
            "coord_precision": "approximate_centroid",
            "source": "Mapcarta / OSM (15°22'10\"N, 73°49'58\"E)",
            "notes": "Scuba departure bay & ghost-net recovery staging area near Grande Island.",
        },
    ]

    # Sanity-check distances from nearest coastline vertex
    coast_pts: list[tuple[float, float]] = []
    for f in fc["features"]:
        g = f["geometry"]
        pts = g["coordinates"] if g["type"] == "LineString" else g["coordinates"][0]
        for lon, lat in pts:
            if lon < 74.35:
                coast_pts.append((lat, lon))

    max_dist_km = 0.0
    distant_warnings: list[str] = []
    for s in sites:
        slat, slon = s["lat"], s["lon"]
        cos_lat = math.cos(math.radians(slat))
        best_km = min(
            math.hypot((slat - clat) * 111.32, (slon - clon) * 111.32 * cos_lat)
            for clat, clon in coast_pts
        )
        s["dist_to_coast_km"] = round(best_km, 2)
        if best_km > max_dist_km:
            max_dist_km = best_km
        if best_km > 6.0:
            distant_warnings.append(f"{s['id']} ({best_km:.2f} km)")

    payload = {
        "meta": {
            "generated_utc": utc_now().isoformat(),
            "site_count": len(sites),
            "precision_breakdown": dict(Counter(s["coord_precision"] for s in sites)),
            "max_dist_to_osm_coast_km": round(max_dist_km, 2),
            "honesty_note": (
                "Official published coordinates are distinguished from approximate beach/harbor "
                "centroids. Exact wreck micro-coordinates are intentionally NOT invented."
            ),
        },
        "sites": sites,
    }
    out_path = OUT_DIR / "goa_hotspots.json"
    size = write_compact_json(out_path, payload, indent=2)
    print(
        f"  Saved {out_path.name} ({size/1024:.1f} KB) | {len(sites)} sites | "
        f"max dist to coast={max_dist_km:.2f} km | warnings={distant_warnings}"
    )
    print("\nASCII Coastline + Hotspot Check (* = hotspot, # = coast, o = island):")
    print(_ascii_coastline_check(fc, sites))
    return {"file": str(out_path), "size_bytes": size, "meta": payload["meta"]}


def main() -> None:
    t0 = time.time()
    print(f"=== Goa + Malvan Live Data Fetch ({utc_now().isoformat()}) ===")
    r1 = fetch_open_meteo_grid()
    r2 = fetch_ioc_marm_tide()
    r3 = fetch_obis_goa()
    r4, fc = fetch_goa_coastline()
    r5 = build_goa_hotspots(fc)

    total_bytes = sum(r["size_bytes"] for r in (r1, r2, r3, r4, r5))
    elapsed = time.time() - t0
    print("\n=== SUMMARY ===")
    for r in (r1, r2, r3, r4, r5):
        p = Path(r["file"])
        # Re-read to guarantee valid JSON on disk
        json.loads(p.read_text(encoding="utf-8"))
        print(f"  OK  {p.name:<24} {r['size_bytes']/1024:7.1f} KB")
    print(f"  TOTAL: {total_bytes/1024:.1f} KB ({total_bytes/1024/1024:.2f} MB) in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
