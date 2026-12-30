#!/usr/bin/env python3
"""
UNTANGLE — Round 1 Data-Feasibility & Physics PoC Simulator
Uses REAL live Open-Meteo Marine/Weather + IOC Mormugao Tide + OBIS v3 + Goa Coastline GeoJSON.
NOTE: Pre-hackathon feasibility PoC only. Full production app will be engineered fresh
during Goa Buildathon '27's 36-hour sprint.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.path import Path as MplPath

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = DATA_DIR / "sim_output.json"

RNG = np.random.default_rng(20270116)  # deterministic for reproducible PoC

# Domain bbox for Goa + Malvan Konkan Corridor
LON_MIN, LON_MAX = 73.20, 74.12
LAT_MIN, LAT_MAX = 14.85, 16.12

# Earth meters per degree at mid-Goa latitude (~15.45 N)
MID_LAT_RAD = math.radians(15.45)
M_PER_DEG_LAT = 110_650.0
M_PER_DEG_LON = 111_320.0 * math.cos(MID_LAT_RAD)


def load_json(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def build_land_polygons(geojson: dict[str, Any]) -> list[MplPath]:
    """Extract shapely-free matplotlib Path polygons for fast vectorized landmasking (mainland + islands only)."""
    polys: list[MplPath] = []
    feats = geojson.get("features", [geojson] if geojson.get("type") == "Feature" else [])
    for feat in feats:
        kind = (feat.get("properties") or {}).get("kind", "")
        if kind == "coastline":
            continue
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates", [])
        if gtype == "Polygon":
            if coords and len(coords[0]) >= 3:
                polys.append(MplPath(np.asarray(coords[0], dtype=float)))
        elif gtype == "MultiPolygon":
            for poly in coords:
                if poly and len(poly[0]) >= 3:
                    polys.append(MplPath(np.asarray(poly[0], dtype=float)))
    return polys


def is_on_land(lons: np.ndarray, lats: np.ndarray, land_polys: list[MplPath]) -> np.ndarray:
    """Return boolean mask of points inside any land polygon."""
    if not land_polys:
        return np.zeros_like(lons, dtype=bool)
    pts = np.column_stack([lons, lats])
    mask = np.zeros(len(lons), dtype=bool)
    for p in land_polys:
        # bbox pre-filter for speed
        ext = p.get_extents()
        cand = (
            (~mask)
            & (lons >= ext.x0)
            & (lons <= ext.x1)
            & (lats >= ext.y0)
            & (lats <= ext.y1)
        )
        if np.any(cand):
            mask[cand] = p.contains_points(pts[cand])
    return mask


def parse_meteo_grid(meteo: dict[str, Any]) -> dict[str, Any]:
    """
    Build structured arrays (n_times, n_lat, n_lon) for u_c, v_c, u_w, v_w, swh, ssh
    matching fetch_live_data.py schema: { meta, times, cells: [...] } (all speeds m/s!).
    """
    cells = meteo.get("cells") or meteo.get("points") or meteo.get("grid") or []
    if not cells:
        raise ValueError("open_meteo_grid.json contains no cells")

    times = meteo.get("times") or []
    lats = sorted({round(float(c.get("req_lat", c.get("lat"))), 4) for c in cells})
    lons = sorted({round(float(c.get("req_lon", c.get("lon"))), 4) for c in cells})
    lat_idx = {v: i for i, v in enumerate(lats)}
    lon_idx = {v: i for i, v in enumerate(lons)}

    n_t = len(times)
    shape = (n_t, len(lats), len(lons))
    u_c = np.full(shape, np.nan, dtype=np.float64)
    v_c = np.full(shape, np.nan, dtype=np.float64)
    u_w = np.full(shape, np.nan, dtype=np.float64)
    v_w = np.full(shape, np.nan, dtype=np.float64)
    swh = np.full(shape, np.nan, dtype=np.float64)
    ssh = np.full(shape, np.nan, dtype=np.float64)

    for c in cells:
        iy = lat_idx[round(float(c.get("req_lat", c.get("lat"))), 4)]
        ix = lon_idx[round(float(c.get("req_lon", c.get("lon"))), 4)]

        c_spd = c.get("oc_vel")
        c_dir = c.get("oc_dir")
        wh = c.get("wave_h")
        sl = c.get("sea_lvl")
        w_spd = c.get("wind_spd")
        w_dir = c.get("wind_dir")

        if c.get("has_marine_data", True) and c_spd is not None and c_dir is not None:
            cs = np.array([np.nan if x is None else float(x) for x in c_spd[:n_t]])
            cd = np.array([np.nan if x is None else math.radians(float(x)) for x in c_dir[:n_t]])
            # Marine current direction = heading TOWARD (0=N, 90=E)
            u_c[: len(cs), iy, ix] = cs * np.sin(cd)
            v_c[: len(cs), iy, ix] = cs * np.cos(cd)

        if w_spd is not None and w_dir is not None:
            ws = np.array([np.nan if x is None else float(x) for x in w_spd[:n_t]])
            # Weather wind direction = blowing FROM -> add 180 deg for drift vector
            wd = np.array([np.nan if x is None else math.radians(float(x) + 180.0) for x in w_dir[:n_t]])
            u_w[: len(ws), iy, ix] = ws * np.sin(wd)
            v_w[: len(ws), iy, ix] = ws * np.cos(wd)

        if c.get("has_marine_data", True) and wh is not None:
            arr = np.array([np.nan if x is None else float(x) for x in wh[:n_t]])
            swh[: len(arr), iy, ix] = arr
        if c.get("has_marine_data", True) and sl is not None:
            arr = np.array([np.nan if x is None else float(x) for x in sl[:n_t]])
            ssh[: len(arr), iy, ix] = arr

    return {
        "times": times,
        "lats": np.array(lats, dtype=np.float64),
        "lons": np.array(lons, dtype=np.float64),
        "u_c": u_c,
        "v_c": v_c,
        "u_w": u_w,
        "v_w": v_w,
        "swh": swh,
        "ssh": ssh,
        "raw_cells": cells,
    }


def fill_nearest_sea(arr2d: np.ndarray) -> np.ndarray:
    """Replace NaN land cells with nearest valid sea cell for smooth coastal interpolation."""
    valid = np.isfinite(arr2d)
    if np.all(valid):
        return arr2d
    if not np.any(valid):
        return np.zeros_like(arr2d)
    out = arr2d.copy()
    vy, vx = np.where(valid)
    ny, nx = np.where(~valid)
    dists = (ny[:, None] - vy[None, :]) ** 2 + (nx[:, None] - vx[None, :]) ** 2
    nearest = np.argmin(dists, axis=1)
    out[ny, nx] = arr2d[vy[nearest], vx[nearest]]
    return out


def interp_field(
    field3d: np.ndarray,
    lons_g: np.ndarray,
    lats_g: np.ndarray,
    t_idx: float,
    plon: np.ndarray,
    plat: np.ndarray,
) -> np.ndarray:
    """Bilinear spatial + linear temporal interpolation on regular Open-Meteo grid."""
    n_t, n_lat, n_lon = field3d.shape
    t_c = float(np.clip(t_idx, 0.0, n_t - 1.0001))
    t0 = int(t_c)
    t1 = min(t0 + 1, n_t - 1)
    wt = t_c - t0

    f = (1.0 - wt) * field3d[t0] + wt * field3d[t1]

    fx = np.clip((plon - lons_g[0]) / max(lons_g[-1] - lons_g[0], 1e-6), 0.0, 1.0) * (n_lon - 1)
    fy = np.clip((plat - lats_g[0]) / max(lats_g[-1] - lats_g[0], 1e-6), 0.0, 1.0) * (n_lat - 1)
    ix0 = np.clip(fx.astype(int), 0, n_lon - 2)
    iy0 = np.clip(fy.astype(int), 0, n_lat - 2)
    wx = fx - ix0
    wy = fy - iy0

    c00 = f[iy0, ix0]
    c10 = f[iy0, ix0 + 1]
    c01 = f[iy0 + 1, ix0]
    c11 = f[iy0 + 1, ix0 + 1]
    return (1 - wy) * ((1 - wx) * c00 + wx * c10) + wy * ((1 - wx) * c01 + wx * c11)


def haversine_nm(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r_km = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    km = 2 * r_km * math.asin(min(1.0, math.sqrt(a)))
    return km / 1.852


def seed_particles(
    n_total: int,
    sites: list[dict[str, Any]],
    land_polys: list[MplPath],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Seed particles in coastal fishing corridors weighted by real Goa/Malvan fleet share.
    Gear classes: 0 = Pelagic Gillnet (PA6/PP), 1 = Bottom Trawl (HDPE), 2 = Biofouling Ghost Ball.
    """
    corridors = [
        # (lon_center, lat_center, lon_spread, lat_spread, weight)
        (73.79, 15.16, 0.09, 0.08, 0.30),  # Cutbona South Goa trawler corridor
        (73.68, 15.50, 0.09, 0.08, 0.24),  # Malim North Goa trawler/purse-seine corridor
        (73.70, 15.35, 0.07, 0.06, 0.19),  # Vasco / Grande Island / Bogmalo shelf
        (73.63, 15.61, 0.07, 0.06, 0.09),  # Chapora / Morjim gillnet corridor
        (73.85, 15.05, 0.06, 0.05, 0.07),  # Agonda / Talpona southern belt
        (73.37, 16.01, 0.07, 0.07, 0.11),  # Malvan / Sindhudurg corridor
    ]
    weights = np.array([c[4] for c in corridors])
    weights /= weights.sum()
    counts = RNG.multinomial(n_total, weights)

    lons_list, lats_list = [], []
    for (lc, tc, ls, ts, _), cnt in zip(corridors, counts):
        got_lon, got_lat = [], []
        attempts = 0
        while len(got_lon) < cnt and attempts < 20:
            attempts += 1
            batch = max(cnt * 2, 100)
            cl = RNG.normal(lc, ls, batch)
            ct = RNG.normal(tc, ts, batch)
            ok = (cl >= LON_MIN + 0.04) & (cl <= LON_MAX - 0.04) & (ct >= LAT_MIN + 0.04) & (ct <= LAT_MAX - 0.04)
            cl, ct = cl[ok], ct[ok]
            if len(cl) == 0:
                continue
            land = is_on_land(cl, ct, land_polys)
            sea_l, sea_t = cl[~land], ct[~land]
            got_lon.extend(sea_l.tolist())
            got_lat.extend(sea_t.tolist())
        lons_list.extend(got_lon[:cnt])
        lats_list.extend(got_lat[:cnt])

    plon = np.array(lons_list, dtype=np.float64)
    plat = np.array(lats_list, dtype=np.float64)
    # Mix reflects Goa ALDFG dominance: passive gillnets highest, then trawl, then tangled ghost balls
    gclass = RNG.choice([0, 1, 2], size=len(plon), p=[0.46, 0.28, 0.26])
    return plon, plat, gclass


def run_lagrangian(
    grid: dict[str, np.ndarray],
    plon0: np.ndarray,
    plat0: np.ndarray,
    gclass: np.ndarray,
    land_polys: list[MplPath],
    snag_sites: list[tuple[float, float, float]],
    t_start_idx: float,
    hours: int,
    direction: int = 1,
    dt_hours: float = 1.0,
    record_every: int = 3,
    kh: float = 8.0,
) -> dict[str, Any]:
    """
    Vectorized Lagrangian particle integration with:
    - Open-Meteo surface current advection
    - Gear-class windage + biofouling sinking decay
    - Horizontal eddy diffusion
    - Land-collision beaching & reef/wreck snagging (forward mode only)
    """
    n = len(plon0)
    plon = plon0.copy()
    plat = plat0.copy()
    # status: 0=floating, 1=mid-water/sinking, 2=snagged, 3=beached
    status = np.where(gclass == 1, 1, 0).astype(np.int32)
    age_days = np.zeros(n, dtype=np.float64)

    base_wind = np.where(gclass == 0, 0.032, np.where(gclass == 1, 0.004, 0.018))
    cur_scale = np.where(gclass == 0, 1.00, np.where(gclass == 1, 0.42, 0.86))
    # Characteristic biofouling days to sink (illustrative engineering priors)
    tau_sink = np.where(gclass == 0, 14.0, np.where(gclass == 1, 0.3, 5.2))

    dt_s = dt_hours * 3600.0
    sigma_m = math.sqrt(2.0 * kh * dt_s)

    snapshots = []
    steps = int(hours / dt_hours)

    for s in range(steps + 1):
        t_h = s * dt_hours
        if s % record_every == 0:
            snapshots.append(
                {
                    "h": int(t_h),
                    "lon": np.round(plon, 4).tolist(),
                    "lat": np.round(plat, 4).tolist(),
                    "st": status.tolist(),
                }
            )
        if s == steps:
            break

        t_curr = t_start_idx + direction * t_h
        active = (status == 0) | (status == 1)
        if not np.any(active):
            continue

        # Biofouling sinking decay factor (forward mode)
        if direction > 0:
            age_days += dt_hours / 24.0
            float_fac = 1.0 / (1.0 + np.exp((age_days - tau_sink) / 2.2))
            sink_now = (status == 0) & (float_fac < 0.48)
            status[sink_now] = 1
        else:
            float_fac = np.ones(n, dtype=np.float64)

        uc = interp_field(grid["u_c"], grid["lons"], grid["lats"], t_curr, plon[active], plat[active])
        vc = interp_field(grid["v_c"], grid["lons"], grid["lats"], t_curr, plon[active], plat[active])
        uw = interp_field(grid["u_w"], grid["lons"], grid["lats"], t_curr, plon[active], plat[active])
        vw = interp_field(grid["v_w"], grid["lons"], grid["lats"], t_curr, plon[active], plat[active])

        # Effective windage decays smoothly as net biofouls and dips below surface
        wf = base_wind[active] * (0.20 + 0.80 * float_fac[active])
        cs = cur_scale[active] * (0.65 + 0.35 * float_fac[active])

        # Slight Stokes drift proxy aligned with wind (~0.4% wind, avoiding double-counting with SMOC)
        u_tot = direction * (cs * uc + (wf + 0.004 * float_fac[active]) * uw)
        v_tot = direction * (cs * vc + (wf + 0.004 * float_fac[active]) * vw)

        dx_m = u_tot * dt_s + RNG.normal(0.0, sigma_m, size=uc.shape)
        dy_m = v_tot * dt_s + RNG.normal(0.0, sigma_m, size=vc.shape)

        # In forward mode, bottom-trawl class near shelf moves slowly and resists offshore loss
        cand_lon = plon[active] + dx_m / M_PER_DEG_LON
        cand_lat = plat[active] + dy_m / M_PER_DEG_LAT

        # Keep inside domain
        cand_lon = np.clip(cand_lon, LON_MIN + 0.005, LON_MAX - 0.005)
        cand_lat = np.clip(cand_lat, LAT_MIN + 0.005, LAT_MAX - 0.005)

        hit_land = is_on_land(cand_lon, cand_lat, land_polys)
        act_idx = np.where(active)[0]

        if direction > 0:
            # Move sea particles; beach land-hit particles at last coastal edge
            sea_ok = ~hit_land
            plon[act_idx[sea_ok]] = cand_lon[sea_ok]
            plat[act_idx[sea_ok]] = cand_lat[sea_ok]
            status[act_idx[hit_land]] = 3

            # Probabilistic snagging near documented reefs / wrecks (stronger for sinking/trawl nets!)
            still_in = act_idx[sea_ok]
            for slon, slat, srad_deg in snag_sites:
                d2 = (plon[still_in] - slon) ** 2 + (plat[still_in] - slat) ** 2
                inside = d2 <= (srad_deg ** 2)
                if np.any(inside):
                    cand_s = still_in[inside]
                    p_snag = np.where(gclass[cand_s] == 1, 0.22, np.where(gclass[cand_s] == 2, 0.14, 0.05))
                    snagged = RNG.random(len(cand_s)) < p_snag
                    status[cand_s[snagged]] = 2
        else:
            # Reverse hindcast: reflect off coastline gently so origin cone stays in ocean
            sea_ok = ~hit_land
            plon[act_idx[sea_ok]] = cand_lon[sea_ok]
            plat[act_idx[sea_ok]] = cand_lat[sea_ok]

    return {
        "final_lon": plon,
        "final_lat": plat,
        "final_status": status,
        "gclass": gclass,
        "snapshots": snapshots,
    }


def make_density_cells(
    lons: np.ndarray,
    lats: np.ndarray,
    weights: np.ndarray | None = None,
    dlon: float = 0.045,
    dlat: float = 0.045,
    min_rel: float = 0.04,
) -> list[dict[str, Any]]:
    """Aggregate particles into clean compact grid/hex-like probability cells."""
    if len(lons) == 0:
        return []
    w = np.ones(len(lons)) if weights is None else weights
    ix = np.floor((lons - LON_MIN) / dlon).astype(int)
    iy = np.floor((lats - LAT_MIN) / dlat).astype(int)
    buckets: dict[tuple[int, int], float] = {}
    for a, b, val in zip(ix.tolist(), iy.tolist(), w.tolist()):
        buckets[(a, b)] = buckets.get((a, b), 0.0) + val
    max_v = max(buckets.values()) if buckets else 1.0
    cells = []
    for (a, b), val in buckets.items():
        p = val / max_v
        if p < min_rel:
            continue
        cells.append(
            {
                "lon": round(LON_MIN + (a + 0.5) * dlon, 4),
                "lat": round(LAT_MIN + (b + 0.5) * dlat, 4),
                "p": round(float(p), 3),
                "count": round(float(val), 1),
            }
        )
    cells.sort(key=lambda c: c["p"], reverse=True)
    return cells


def main() -> None:
    meteo_raw = load_json("open_meteo_grid.json")
    tide_raw = load_json("ioc_marm_tide.json")
    obis_raw = load_json("obis_goa.json")
    coast = load_json("goa_coastline.geojson")
    hotspots_raw = load_json("goa_hotspots.json")

    land_polys = build_land_polygons(coast)
    raw_grid = parse_meteo_grid(meteo_raw)
    n_t = len(raw_grid["times"])

    # Fill land NaNs per timestep for seamless coastal bilinear interpolation
    grid = {
        "times": raw_grid["times"],
        "lons": raw_grid["lons"],
        "lats": raw_grid["lats"],
        "u_c": np.array([fill_nearest_sea(raw_grid["u_c"][t]) for t in range(n_t)]),
        "v_c": np.array([fill_nearest_sea(raw_grid["v_c"][t]) for t in range(n_t)]),
        "u_w": np.array([fill_nearest_sea(raw_grid["u_w"][t]) for t in range(n_t)]),
        "v_w": np.array([fill_nearest_sea(raw_grid["v_w"][t]) for t in range(n_t)]),
        "swh": np.array([fill_nearest_sea(raw_grid["swh"][t]) for t in range(n_t)]),
        "ssh": np.array([fill_nearest_sea(raw_grid["ssh"][t]) for t in range(n_t)]),
    }

    # Pick "now" near index corresponding to current UTC (or 60% into window = 5 past + 3 forecast)
    t_now = min(max(int(n_t * 0.62), 24), max(n_t - 73, 0))
    hours_fwd = min(72, n_t - 1 - t_now)
    hours_back = min(120, t_now)

    # Extract real sites
    sites = hotspots_raw.get("sites") or hotspots_raw.get("hotspots") or []
    snag_sites = []
    jetties = []
    for s in sites:
        cat = str(s.get("category") or s.get("type") or "").lower()
        if any(k in cat for k in ("reef", "wreck", "sanctuary", "snag", "island")):
            rad = 0.035 if "malvan" in s.get("name", "").lower() else 0.025
            snag_sites.append((float(s["lon"]), float(s["lat"]), rad))
        if "jetty" in cat or "hub" in cat:
            jetties.append(s)
    if not jetties:
        jetties = [
            {"name": "Cutbona Jetty", "lon": 73.9541, "lat": 15.1590},
            {"name": "Malim Jetty", "lon": 73.8339, "lat": 15.5052},
            {"name": "Vasco (Khariwada)", "lon": 73.8157, "lat": 15.3959},
        ]

    # Ocean telemetry stats at t_now (sea cells only!)
    uc_now = raw_grid["u_c"][t_now]
    vc_now = raw_grid["v_c"][t_now]
    uw_now = raw_grid["u_w"][t_now]
    vw_now = raw_grid["v_w"][t_now]
    swh_now = raw_grid["swh"][t_now]

    c_mag = np.hypot(uc_now, vc_now)
    w_mag = np.hypot(uw_now, vw_now)
    valid_c = c_mag[np.isfinite(c_mag)]
    valid_w = w_mag[np.isfinite(w_mag)]
    valid_swh = swh_now[np.isfinite(swh_now)]

    mean_uc = float(np.nanmean(uc_now)) if np.any(np.isfinite(uc_now)) else 0.0
    mean_vc = float(np.nanmean(vc_now)) if np.any(np.isfinite(vc_now)) else 0.0
    mean_c_dir = (math.degrees(math.atan2(mean_uc, mean_vc)) + 360.0) % 360.0
    mean_uw = float(np.nanmean(uw_now)) if np.any(np.isfinite(uw_now)) else 0.0
    mean_vw = float(np.nanmean(vw_now)) if np.any(np.isfinite(vw_now)) else 0.0
    mean_w_to = (math.degrees(math.atan2(mean_uw, mean_vw)) + 360.0) % 360.0

    # 1) Full 3,600-particle FORWARD ensemble
    plon0, plat0, gclass0 = seed_particles(3600, sites, land_polys)
    fwd = run_lagrangian(
        grid, plon0, plat0, gclass0, land_polys, snag_sites,
        t_start_idx=t_now, hours=hours_fwd, direction=+1, dt_hours=1.0, record_every=3, kh=10.0,
    )

    # Subset 480 trajectories for silky-smooth 60fps canvas animation
    keep_idx = np.linspace(0, len(plon0) - 1, min(480, len(plon0)), dtype=int)
    fwd_tracks = {
        "gclass": gclass0[keep_idx].tolist(),
        "snapshots": [
            {
                "h": snap["h"],
                "lon": [snap["lon"][i] for i in keep_idx],
                "lat": [snap["lat"][i] for i in keep_idx],
                "st": [snap["st"][i] for i in keep_idx],
            }
            for snap in fwd["snapshots"]
        ],
    }

    # 2) Forward density cells at key horizons
    fwd_cells_72 = make_density_cells(fwd["final_lon"], fwd["final_lat"], dlon=0.045, dlat=0.045, min_rel=0.06)

    # 3) OBIS points ([lat, lon, taxon, group] array format!)
    obis_pts = obis_raw.get("points") or []
    if obis_pts and isinstance(obis_pts[0], list):
        obis_lats = np.array([float(p[0]) for p in obis_pts])
        obis_lons = np.array([float(p[1]) for p in obis_pts])
    else:
        obis_lons = np.array([float(p["lon"]) for p in obis_pts]) if obis_pts else np.array([])
        obis_lats = np.array([float(p["lat"]) for p in obis_pts]) if obis_pts else np.array([])

    # 4) Score Top 12 Priority Retrieval Targets via Exact EVR Formula
    mean_swh = float(np.nanmean(valid_swh)) if len(valid_swh) else 0.85
    priority = []
    for cell in fwd_cells_72[:36]:
        clon, clat, p_net = cell["lon"], cell["lat"], cell["p"]
        # Skip cells squarely on land
        if is_on_land(np.array([clon]), np.array([clat]), land_polys)[0]:
            continue
        # Count nearby OBIS biodiversity occurrences within ~0.12 deg (~13 km)
        if len(obis_lons):
            nearby_obis = int(np.sum((obis_lons - clon) ** 2 + (obis_lats - clat) ** 2 <= 0.12 ** 2))
        else:
            nearby_obis = 0
        # Snag proximity (Grande Island / Bogmalo / Malvan)
        near_snag = any(
            (clon - sl) ** 2 + (clat - st) ** 2 <= (0.045 ** 2) for sl, st, _ in snag_sites
        )
        # Distance to nearest jetty
        best_j = min(jetties, key=lambda j: haversine_nm(clon, clat, float(j["lon"]), float(j["lat"])))
        dist_nm = haversine_nm(clon, clat, float(best_j["lon"]), float(best_j["lat"]))
        est_kg = round(35.0 + 185.0 * p_net + (60.0 if near_snag else 0.0), 0)
        eco_risk = round(min(1.0, 0.25 + 0.55 * (nearby_obis / 40.0) + (0.25 if near_snag else 0.0)), 2)
        float_pct = round(0.28 if near_snag else (0.76 if dist_nm > 3.0 else 0.58), 2)
        fuel_inr = round(420.0 + dist_nm * 240.0, 0)  # illustrative diesel estimate

        # Dispatch actor logic based on float/snag/wave gate
        if mean_swh > 1.5 and dist_nm < 3.5:
            actor = "Beach Interception Crew"
            op_cost = round(350.0, 0)
        elif near_snag or float_pct < 0.45:
            actor = "Scuba Dive Team"
            op_cost = round(fuel_inr + 4200.0, 0)
        elif dist_nm <= 10.0 and mean_swh <= 1.5:
            actor = "Tourist / Dolphin Boat"
            op_cost = round(fuel_inr * 0.22 + 300.0, 0)  # opportunistic backhaul!
        else:
            actor = "Returning Trawler"
            op_cost = round(fuel_inr * 0.45 + 450.0, 0)

        evr = round((p_net * est_kg * (eco_risk + 0.35) * (0.45 + 0.55 * float_pct)) / max(op_cost / 1000.0, 0.2), 2)
        tide_note = (
            "Chapora sandbar: high-tide exit required"
            if "chapora" in best_j["name"].lower()
            else f"Sea state {mean_swh:.2f} m · GO"
        )
        priority.append(
            {
                "id": f"Z{len(priority)+1:02d}",
                "lon": clon,
                "lat": clat,
                "p_net": p_net,
                "est_kg": est_kg,
                "eco_risk": eco_risk,
                "float_pct": float_pct,
                "near_snag": near_snag,
                "nearby_obis": nearby_obis,
                "home_jetty": best_j["name"],
                "jetty_lon": float(best_j["lon"]),
                "jetty_lat": float(best_j["lat"]),
                "dist_nm": round(dist_nm, 2),
                "actor": actor,
                "est_cost_inr": op_cost,
                "evr": evr,
                "tide_note": tide_note,
            }
        )
        if len(priority) >= 12:
            break

    priority.sort(key=lambda z: z["evr"], reverse=True)
    for idx, z in enumerate(priority, start=1):
        z["rank"] = idx

    # 5) REVERSE HINDCAST from Velsao-Varca-Mobor (101 of 167 cetacean strandings!)
    v_lon0 = np.clip(RNG.normal(73.84, 0.025, 900), LON_MIN + 0.04, LON_MAX - 0.04)
    v_lat0 = np.clip(RNG.normal(15.27, 0.055, 900), LAT_MIN + 0.04, LAT_MAX - 0.04)
    v_land = is_on_land(v_lon0, v_lat0, land_polys)
    v_lon0 = np.where(v_land, v_lon0 - 0.055, v_lon0)
    v_class = RNG.choice([0, 2], size=len(v_lon0), p=[0.65, 0.35])
    hind_v = run_lagrangian(
        grid, v_lon0, v_lat0, v_class, land_polys, snag_sites,
        t_start_idx=t_now, hours=hours_back, direction=-1, dt_hours=1.0, record_every=4, kh=11.0,
    )
    h_idx = np.linspace(0, len(v_lon0) - 1, 240, dtype=int)
    hindcast_velsao = {
        "label": "Velsao–Varca–Mobor Stranding Belt (101 / 61.2% of WII cetacean strandings)",
        "anchor": [73.88, 15.27],
        "hours_back": hours_back,
        "origin_cells": make_density_cells(hind_v["final_lon"], hind_v["final_lat"], dlon=0.05, dlat=0.05, min_rel=0.08)[:45],
        "snapshots": [
            {
                "h": snap["h"],
                "lon": [snap["lon"][i] for i in h_idx],
                "lat": [snap["lat"][i] for i in h_idx],
            }
            for snap in hind_v["snapshots"]
        ],
    }

    # 6) Delay-Cost Curve (12h -> 60d biofouling physics — illustrative INR/kg economics!)
    horizons_h = [12, 24, 48, 72, 168, 336, 720, 1440]
    horizon_labels = ["12h", "24h", "48h", "72h", "7d", "14d", "30d", "60d"]
    delay_curve = []
    for hh, lbl in zip(horizons_h, horizon_labels):
        d = hh / 24.0
        # Weighted average across our 3-class Goa fleet mix (0.46 A, 0.28 B, 0.26 C)
        fA = 1.0 / (1.0 + math.exp((d - 14.0) / 2.2))
        fB = 1.0 / (1.0 + math.exp((d - 0.3) / 0.5))
        fC = 1.0 / (1.0 + math.exp((d - 5.2) / 2.2))
        float_frac = round(0.46 * fA + 0.28 * fB + 0.26 * fC, 3)
        submerged_frac = round(1.0 - float_frac, 3)
        # Illustrative unit recovery cost (INR/kg): surface backhaul ~28, mixed ~95, full dive ~240
        rec_cost = round(28.0 * float_frac + 240.0 * submerged_frac, 0)
        # Washed PA6/mixed resale decays slightly with fragmentation/biofouling
        resale = round(115.0 * (0.45 + 0.55 * math.exp(-d / 45.0)), 0)
        eco_idx = round(min(100.0, 18.0 + 82.0 * (1.0 - math.exp(-d / 16.0))), 1)
        delay_curve.append(
            {
                "hours": hh,
                "label": lbl,
                "float_pct": round(float_frac * 100, 1),
                "submerged_pct": round(submerged_frac * 100, 1),
                "est_recovery_cost_inr_kg": rec_cost,
                "washed_resale_inr_kg": resale,
                "csr_gap_inr_kg": max(0.0, round(rec_cost - resale, 0)),
                "eco_damage_index": eco_idx,
            }
        )

    # 7) Honest Spatial Validation against INDEPENDENT (non-jetty) Goa + Malvan hotspots
    ref_hotspots = [
        s for s in sites
        if any(
            k in str(s.get("category") or s.get("type") or "").lower()
            for k in ("reef", "wreck", "stranding", "nesting", "beach", "sanctuary")
        )
        and "jetty" not in str(s.get("category") or s.get("type") or "").lower()
    ]
    top_cells = fwd_cells_72[: max(1, int(len(fwd_cells_72) * 0.25))]
    # Honest sea-cell denominator for the corridor domain (~0.045 deg grid)
    sea_samples_l = np.linspace(LON_MIN + 0.04, LON_MAX - 0.04, 18)
    sea_samples_t = np.linspace(LAT_MIN + 0.04, LAT_MAX - 0.04, 24)
    gx, gy = np.meshgrid(sea_samples_l, sea_samples_t)
    all_sea_approx = int(np.sum(~is_on_land(gx.ravel(), gy.ravel(), land_polys)))
    top_area_pct = round(100.0 * len(top_cells) / max(all_sea_approx, 1), 1)
    hits = []
    for s in ref_hotspots:
        slon, slat = float(s["lon"]), float(s["lat"])
        # Tight 0.08 deg (~8.5 km) proximity radius
        matched = any((c["lon"] - slon) ** 2 + (c["lat"] - slat) ** 2 <= 0.08 ** 2 for c in top_cells)
        if matched:
            hits.append(s.get("name"))
    validation = {
        "documented_sites_checked": len(ref_hotspots),
        "sites_within_top_risk_band": len(hits),
        "hit_rate_pct": round(100.0 * len(hits) / max(len(ref_hotspots), 1), 1),
        "top_band_sea_area_pct": top_area_pct,
        "radius_km": 8.5,
        "matched_names": hits[:8],
        "caveat": "8.5 km check vs. non-jetty Goa/Malvan beaches, reefs & stranding sites (not field trial; seeds use fleet-corridor priors).",
    }

    # 8) Flow-field streamlines payload using snapped marine_lat/marine_lon where available!
    seen_flow = set()
    flow_pts = []
    lat_idx_map = {round(float(v), 4): i for i, v in enumerate(raw_grid["lats"])}
    lon_idx_map = {round(float(v), 4): i for i, v in enumerate(raw_grid["lons"])}
    for c in raw_grid["raw_cells"]:
        if not c.get("has_marine_data", False):
            continue
        iy = lat_idx_map[round(float(c["req_lat"]), 4)]
        ix = lon_idx_map[round(float(c["req_lon"]), 4)]
        if not np.isfinite(raw_grid["u_c"][t_now, iy, ix]):
            continue
        mlon = round(float(c.get("marine_lon", c["req_lon"])), 3)
        mlat = round(float(c.get("marine_lat", c["req_lat"])), 3)
        key = (mlon, mlat)
        if key in seen_flow:
            continue
        seen_flow.add(key)
        flow_pts.append(
            {
                "lon": mlon,
                "lat": mlat,
                "uc": round(float(raw_grid["u_c"][t_now, iy, ix]), 4),
                "vc": round(float(raw_grid["v_c"][t_now, iy, ix]), 4),
                "uw": round(float(raw_grid["u_w"][t_now, iy, ix]), 4) if np.isfinite(raw_grid["u_w"][t_now, iy, ix]) else 0.0,
                "vw": round(float(raw_grid["v_w"][t_now, iy, ix]), 4) if np.isfinite(raw_grid["v_w"][t_now, iy, ix]) else 0.0,
                "swh": round(float(raw_grid["swh"][t_now, iy, ix]), 3) if np.isfinite(raw_grid["swh"][t_now, iy, ix]) else 0.8,
            }
        )

    # 9) Tide chart series (IOC Mormugao observed anomaly + Open-Meteo nearest sea cell MSL)
    tide_obs = tide_raw.get("series") or tide_raw.get("samples") or tide_raw.get("data") or []
    tide_compact = tide_obs[-96:] if len(tide_obs) > 96 else tide_obs
    # Nearest grid cell to Mormugao (~15.41, 73.80)
    m_dist = np.full((len(raw_grid["lats"]), len(raw_grid["lons"])), 1e9)
    for iy, lat in enumerate(raw_grid["lats"]):
        for ix, lon in enumerate(raw_grid["lons"]):
            if np.isfinite(raw_grid["ssh"][t_now, iy, ix]):
                m_dist[iy, ix] = (lat - 15.41) ** 2 + (lon - 73.80) ** 2
    my, mx = np.unravel_index(np.argmin(m_dist), m_dist.shape)
    ssh_series = [
        {"t": grid["times"][t], "m": round(float(grid["ssh"][t, my, mx]), 3)}
        for t in range(max(0, t_now - 48), min(n_t, t_now + 24))
    ]

    output = {
        "meta": {
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "simulation_t0_utc": grid["times"][t_now],
            "hours_forward": hours_fwd,
            "hours_hindcast": hours_back,
            "n_ensemble_particles": len(plon0),
            "ocean_mean_current_ms": round(float(np.nanmean(valid_c)), 3) if len(valid_c) else 0.0,
            "ocean_mean_current_kn": round(float(np.nanmean(valid_c)) * 1.94384, 2) if len(valid_c) else 0.0,
            "ocean_mean_current_dir_deg": round(mean_c_dir, 1),
            "ocean_mean_wind_ms": round(float(np.nanmean(valid_w)), 2) if len(valid_w) else 0.0,
            "ocean_mean_wind_to_deg": round(mean_w_to, 1),
            "ocean_mean_wave_m": round(mean_swh, 2),
            "ocean_max_wave_m": round(float(np.nanmax(valid_swh)), 2) if len(valid_swh) else 0.0,
            "ioc_station": (tide_raw.get("meta") or {}).get("station_code", "marm (Mormugao / GLOSS 281)"),
            "ioc_sample_count": len(tide_obs),
            "obis_total_in_bbox": (obis_raw.get("meta") or {}).get("total_corridor_records") or len(obis_pts),
            "obis_plotted": len(obis_pts),
            "sea_grid_nodes": len(flow_pts),
            "bbox": [LON_MIN, LAT_MIN, LON_MAX, LAT_MAX],
            "disclaimer": "Round 1 Feasibility PoC — live physics + modeled loss priors + illustrative INR/kg recovery estimates. Full app engineered fresh in 36h sprint.",
        },
        "flow_field": flow_pts,
        "forward_cells_72": fwd_cells_72[:140],
        "forward_tracks": fwd_tracks,
        "hindcast_velsao": hindcast_velsao,
        "priority_zones": priority,
        "delay_curve": delay_curve,
        "validation": validation,
        "tide_observed": tide_compact,
        "tide_model": ssh_series,
    }

    OUT_PATH.write_text(json.dumps(output, separators=(",", ":")), encoding="utf-8")
    size_kb = OUT_PATH.stat().st_size / 1024
    print(f"Wrote {OUT_PATH} ({size_kb:.1f} KB)")
    print(f"t0={grid['times'][t_now]} | sea_nodes={len(flow_pts)} | curr={output['meta']['ocean_mean_current_kn']} kn @ {mean_c_dir:.0f} deg | wave={mean_swh:.2f} m | wind={output['meta']['ocean_mean_wind_ms']} m/s")
    print(f"Top zone: {priority[0]['id']} ({priority[0]['actor']}, EVR={priority[0]['evr']}, {priority[0]['est_kg']} kg, ₹{priority[0]['est_cost_inr']})")
    print(f"Validation: {validation['sites_within_top_risk_band']}/{validation['documented_sites_checked']} ({validation['hit_rate_pct']}%) in top {validation['top_band_sea_area_pct']}% area")


if __name__ == "__main__":
    main()
