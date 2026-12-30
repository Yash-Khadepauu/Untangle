#!/usr/bin/env python3
"""
UNTANGLE — Polished 10-Slide Round 1 PPTX Builder for Goa Buildathon '27
Reads REAL stats from poc/data/sim_output.json and embeds captured PoC visuals from poc/media/.
Visual System: Nautical Bathymetric Command (Deep Abyss #061018, Teal #2DD4BF, Amber #F5A524, Coral #FF5A4E)
"""
from __future__ import annotations

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

DOCS_DIR = Path(__file__).resolve().parent
ROOT = DOCS_DIR.parent
DATA_SIM = ROOT / "app" / "data" / "sim_output.json"
LIGHT_DIR = DOCS_DIR / "screenshots" / "light"
OUT_PPTX = DOCS_DIR / "Untangle_Goa_Buildathon_27.pptx"

# Color palette (Hydrographic Command)
BG = RGBColor(6, 16, 24)
BG_ALT = RGBColor(10, 24, 35)
CARD = RGBColor(12, 29, 42)
CARD_DARK = RGBColor(8, 20, 30)
BORDER = RGBColor(38, 78, 96)
INK = RGBColor(235, 243, 245)
INK_DIM = RGBColor(148, 174, 186)
INK_MUTED = RGBColor(96, 124, 138)
TEAL = RGBColor(45, 212, 191)
AMBER = RGBColor(245, 165, 36)
CORAL = RGBColor(255, 90, 78)
VIOLET = RGBColor(192, 132, 252)
EMERALD = RGBColor(52, 211, 153)

FONT_HEAD = "Segoe UI"
FONT_BODY = "Segoe UI"
FONT_MONO = "Consolas"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_bg(slide, color=BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color=CARD, line_color=BORDER, line_pt=0.75, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, left, top, width, height)
    if radius:
        try:
            shp.adjustments[0] = 0.06
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if line_color is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    return shp


def add_text(
    slide, left, top, width, height, text, size=14, color=INK, bold=False,
    font=FONT_BODY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.18, italic=False
):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def add_header(slide, kicker: str, title: str, slide_num: int):
    # Subtle top accent bar
    add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.06), fill_color=TEAL, line_color=None, radius=False)
    add_text(slide, Inches(0.65), Inches(0.32), Inches(9.5), Inches(0.32), kicker.upper(),
             size=10, color=TEAL, bold=True, font=FONT_MONO)
    add_text(slide, Inches(0.65), Inches(0.60), Inches(11.6), Inches(0.68), title,
             size=24, color=INK, bold=True, font=FONT_HEAD, line_spacing=1.1)
    # Divider line
    add_rect(slide, Inches(0.65), Inches(1.26), Inches(12.03), Inches(0.015), fill_color=BORDER, line_color=None, radius=False)
    # Slide tag
    add_text(slide, Inches(11.7), Inches(0.32), Inches(1.0), Inches(0.30),
             f"{slide_num:02d} / 10", size=10, color=INK_MUTED, bold=True, font=FONT_MONO, align=PP_ALIGN.RIGHT)


def add_footer(slide, text: str):
    add_text(slide, Inches(0.65), Inches(7.04), Inches(12.0), Inches(0.32),
             text, size=8.5, color=INK_MUTED, font=FONT_MONO)


def add_pill(slide, left, top, width, height, text, color=TEAL, bg=RGBColor(10, 44, 48)):
    shp = add_rect(slide, left, top, width, height, fill_color=bg, line_color=color, line_pt=0.9)
    tf = shp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT_MONO
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = color
    return shp


def add_notes(slide, notes: str):
    slide.notes_slide.notes_text_frame.text = notes


def main():
    sim = json.loads(DATA_SIM.read_text(encoding="utf-8"))
    meta = sim["meta"]
    val = sim["validation"]
    top_z = sim["priority_zones"][0]

    shot1 = LIGHT_DIR / "01_find_nets_today.png"
    shot2 = LIGHT_DIR / "02_trace_back_5_days.png"
    shot3 = LIGHT_DIR / "03_delay_impact_14d.png"
    shot4 = LIGHT_DIR / "04_rerouted_empty_skip.png"

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # ============================================================
    # SLIDE 1 — COVER
    # ============================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    add_rect(s1, Inches(0), Inches(0), SLIDE_W, Inches(0.08), fill_color=TEAL, line_color=None, radius=False)
    # Right side: crisp tightly-framed live PoC map preview
    if shot1.exists():
        add_rect(s1, Inches(7.05), Inches(1.85), Inches(5.70), Inches(3.29), fill_color=CARD_DARK, line_color=TEAL, line_pt=1.2)
        s1.shapes.add_picture(str(shot1), Inches(7.15), Inches(1.95), width=Inches(5.50))
        add_text(s1, Inches(7.10), Inches(5.26), Inches(5.60), Inches(0.32),
                 f"Live Goa Feasibility PoC  ·  {meta['ocean_mean_current_kn']} kn current  ·  {meta['obis_total_in_bbox']:,} OBIS records",
                 size=8.8, color=INK_DIM, font=FONT_MONO, align=PP_ALIGN.CENTER)

    add_pill(s1, Inches(0.65), Inches(1.25), Inches(3.35), Inches(0.32),
             "GOA BUILDATHON ’27 · ROUND 1", color=AMBER, bg=RGBColor(42, 30, 12))
    add_text(s1, Inches(0.65), Inches(1.78), Inches(6.2), Inches(1.05),
             "UNTANGLE", size=54, color=INK, bold=True, font=FONT_HEAD)
    add_text(s1, Inches(0.65), Inches(2.82), Inches(6.0), Inches(0.85),
             "Recovering Goa’s Ghost Nets Before They Sink.",
             size=24, color=TEAL, bold=True, line_spacing=1.15)
    add_text(s1, Inches(0.65), Inches(3.68), Inches(6.0), Inches(1.1),
             "A bi-directional physics, smart-dispatch, and circular-recovery engine turning lost fishing gear into prioritized, self-funded recoveries across the Goa + Malvan corridor.",
             size=14, color=INK_DIM, line_spacing=1.35)

    # Bottom metadata bar
    add_rect(s1, Inches(0.65), Inches(5.32), Inches(6.0), Inches(1.18), fill_color=CARD, line_color=BORDER)
    add_text(s1, Inches(0.88), Inches(5.47), Inches(5.5), Inches(0.28),
             "TRACK:  Data Science & Analytics  |  PILOT:  Goa + Malvan (104+ km)",
             size=10, color=INK, bold=True, font=FONT_MONO)
    add_text(s1, Inches(0.88), Inches(5.80), Inches(5.5), Inches(0.28),
             "TEAM:   [Team Name]  ·  [Member 1 · Member 2 · Member 3 · Member 4]",
             size=9.5, color=INK_DIM, font=FONT_MONO)
    add_text(s1, Inches(0.88), Inches(6.11), Inches(5.5), Inches(0.28),
             "DEMO:   [45s PoC Video URL / QR]  ·  PoC = Data Check Only (Fresh 36h Build)",
             size=9, color=AMBER, font=FONT_MONO)
    add_footer(s1, "Original submission for Goa Buildathon ’27 (36-hour offline sprint)  ·  All APIs HTTP-verified Dec 30–31, 2026")
    add_notes(s1, "Hook: Ghost nets are silently piling up off Goa right now. Today we present UNTANGLE — a closed-loop physics, dispatch, and circular-recovery engine verified on live Goa ocean data, built to ship fresh in 36 hours.")

    # ============================================================
    # SLIDE 2 — PROBLEM STATEMENT
    # ============================================================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "01 · Problem Statement", "Goa isn’t facing a hypothetical issue — lost nets are piling up right now.", 2)

    stats = [
        ("15,818 kg", "GOA GHOST NETS RECOVERED", "Mar 2024 – Dec 2026 (TREE / ICG / EGF).\n5,000+ kg est. still unretrieved (+4,020+ kg off Malvan reefs).", CORAL),
        ("205.75 g/m²", "#1 BEACH LITTER IN INDIA", ">4× national avg (CMFRI, 2017 benchmark).\n36.5% by weight = nylon ropes, fishnets & lines.", AMBER),
        ("1,683", "MEGAFAUNA STRANDINGS (2021–25)", "852 turtles · 461 cetaceans · 375 seabirds.\nWII 2024–25: 167 mammals — 61.2% in Velsao–Varca–Mobor.", VIOLET),
        ("~21% / yr", "WEST-COAST ALDFG LOSS PROXY", "Kerala study (11.6% lost, 7.5% abandoned, 2.3% discarded).\nIndia gillnet losses hit ~1/3 of owner income (FAO/CIFT).", TEAL),
    ]
    for i, (num, lbl, desc, col) in enumerate(stats):
        col_i = i % 2
        row_i = i // 2
        x = Inches(0.65 + col_i * 3.85)
        y = Inches(1.58 + row_i * 2.18)
        add_rect(s2, x, y, Inches(3.60), Inches(1.92), fill_color=CARD, line_color=BORDER)
        add_rect(s2, x, y, Inches(0.08), Inches(1.92), fill_color=col, line_color=None, radius=False)
        add_text(s2, x + Inches(0.24), y + Inches(0.18), Inches(3.15), Inches(0.60), num,
                 size=32, color=col, bold=True, font=FONT_MONO)
        add_text(s2, x + Inches(0.24), y + Inches(0.76), Inches(3.15), Inches(0.30), lbl,
                 size=9.5, color=INK, bold=True, font=FONT_MONO)
        add_text(s2, x + Inches(0.24), y + Inches(1.06), Inches(3.15), Inches(0.78), desc,
                 size=10.5, color=INK_DIM, line_spacing=1.28)

    # Right panel: Goa hotspots summary card
    add_rect(s2, Inches(8.48), Inches(1.58), Inches(4.20), Inches(4.10), fill_color=CARD_DARK, line_color=BORDER)
    add_text(s2, Inches(8.72), Inches(1.78), Inches(3.7), Inches(0.30), "GOA HOTSPOT ANCHORS",
             size=10, color=TEAL, bold=True, font=FONT_MONO)
    hot_lines = [
        ("Cutbona & Benaulim", "South Goa trawler hub & historic drift belt", CORAL),
        ("Velsao–Varca–Mobor", "101 of 167 WII dolphin/porpoise strandings", VIOLET),
        ("Grande Island / S.S. Mary", "100–200 kg snagged nets hauled per wreck dive", TEAL),
        ("Malim & Vasco (Khariwada)", "Primary North & Mormugao fleet bottlenecks", AMBER),
        ("Baga · Morjim · Agonda", "Rising debris demand & Olive Ridley nesting", EMERALD),
        ("Malvan Reefs (Adjacent MH)", "4,020+ kg coral/seabed gear recovered", TEAL),
    ]
    for idx, (nm, note, dot_c) in enumerate(hot_lines):
        yy = Inches(2.18 + idx * 0.56)
        add_rect(s2, Inches(8.74), yy + Inches(0.08), Inches(0.11), Inches(0.11), fill_color=dot_c, line_color=None)
        add_text(s2, Inches(8.96), yy, Inches(3.55), Inches(0.24), nm, size=11, color=INK, bold=True)
        add_text(s2, Inches(8.96), yy + Inches(0.22), Inches(3.55), Inches(0.24), note, size=9.2, color=INK_DIM)

    # Bottom fleet strip
    add_rect(s2, Inches(0.65), Inches(5.96), Inches(12.03), Inches(0.82), fill_color=BG_ALT, line_color=BORDER)
    add_text(s2, Inches(0.88), Inches(6.08), Inches(11.6), Inches(0.56),
             "Goa’s Fleet Reality (Goa DoF / CMFRI):   104 km coastline  ·  41 fishing villages  ·  ~845–856 mechanized trawlers/purse-seiners  ·  1,909 motorized + 318 non-motorized canoes  ·  Peak loss: May cyclones, Jun–Aug monsoon & Sep–Dec crowding.",
             size=11, color=INK, line_spacing=1.3)
    add_footer(s2, "Note: Stranding totals reflect multiple threats (bycatch, strikes, entanglement); Goa-only ghost-net % is unreported. Sources: O Heraldo Dec 2026; CMFRI 2017; WII Dec 2026; Daniel & Thomas 2022; FAO/CIFT Circular 1204.")
    add_notes(s2, "Establish trust instantly with verified Goa-specific numbers AND honest caveats. Mention we deliberately did NOT attribute 100% of strandings solely to ghost nets because no published Goa-only split exists.")

    # ============================================================
    # SLIDE 3 — WHY EXISTING SOLUTIONS FAIL
    # ============================================================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "02 · Gap Analysis", "Why every existing fix breaks on Goa’s coast.", 3)

    cols = [
        ("CROWDSOURCED APPS", "GGGI · Basic GPS Loggers", "Passive pin-drop only",
         "• Zero drift forecasting\n• No recovery dispatch\n• Fishers fear fines/blame\n• Reports go into silos",
         "Result: Empty maps & repeated hackathon clones.", CORAL),
        ("EXPENSIVE HARDWARE", "GhostNetZero · Blue Ocean · NETTAG+", "Built for EU/US budgets",
         "• Side-scan sonar + AUVs\n• Smart buoys: ~$1,400/unit\n• NETTAG+: €2.18M EU grant\n• Unfit for small canoes",
         "Result: Zero fit for Goa’s 2,200+ smaller boats.", AMBER),
        ("FIXED MARINA SKIMMERS", "Seabin V5 & Dock Pumps", "Calm docks ≠ Arabian Sea",
         "• Fails in monsoon waves\n• Can’t pull heavy nets\n• UK 2022 study: mostly seaweed\n• ~60% small-life mortality",
         "Result: High maintenance, misses submerged nets.", VIOLET),
        ("RECYCLING & EPR GAP", "India PWM Rules (2016–26)", "No producer mandate",
         "• CPCB EPR = packaging ONLY\n• Fishing gear is excluded\n• Fouled net = ₹0–₹15/kg scrap\n• Washed PA6 = ₹90–₹200/kg",
         "Result: Nobody funds retrieval or cleaning.", TEAL),
    ]
    for i, (cat, ex, sub, bullets, res, col) in enumerate(cols):
        x = Inches(0.65 + i * 3.06)
        add_rect(s3, x, Inches(1.58), Inches(2.85), Inches(4.25), fill_color=CARD, line_color=BORDER)
        add_rect(s3, x, Inches(1.58), Inches(2.85), Inches(0.08), fill_color=col, line_color=None, radius=False)
        add_text(s3, x + Inches(0.18), Inches(1.78), Inches(2.5), Inches(0.28), cat,
                 size=9.5, color=col, bold=True, font=FONT_MONO)
        add_text(s3, x + Inches(0.18), Inches(2.08), Inches(2.5), Inches(0.45), ex,
                 size=13, color=INK, bold=True, line_spacing=1.12)
        add_text(s3, x + Inches(0.18), Inches(2.60), Inches(2.5), Inches(0.28), sub,
                 size=10, color=INK_DIM, italic=True)
        add_rect(s3, x + Inches(0.18), Inches(2.96), Inches(2.49), Inches(0.015), fill_color=BORDER, line_color=None, radius=False)
        add_text(s3, x + Inches(0.18), Inches(3.12), Inches(2.5), Inches(1.85), bullets,
                 size=11, color=INK_DIM, line_spacing=1.55)
        add_rect(s3, x + Inches(0.14), Inches(5.04), Inches(2.57), Inches(0.62), fill_color=CARD_DARK, line_color=col, line_pt=0.6)
        add_text(s3, x + Inches(0.24), Inches(5.12), Inches(2.37), Inches(0.48), res,
                 size=9.5, color=INK, bold=True, line_spacing=1.2)

    add_rect(s3, Inches(0.65), Inches(6.08), Inches(12.03), Inches(0.70), fill_color=RGBColor(10, 42, 46), line_color=TEAL, line_pt=1.0)
    add_text(s3, Inches(0.85), Inches(6.22), Inches(11.6), Inches(0.42),
             "INSIGHT:  Goa doesn’t need another “report a pin” app or dock suction gadget. It needs a closed  PREDICTION  →  DISPATCH  →  FUNDING  engine.",
             size=13, color=INK, bold=True, align=PP_ALIGN.CENTER)
    add_footer(s3, "Sources: GGGI; WWF GhostNetZero (Feb 2025); SeafoodSource; EU CORDIS; Parker-Jurd et al. (2022, Mar. Pollut. Bull., 750h study); CPCB PWM/EPR Portal.")
    add_notes(s3, "Highlight the Seabin citation specifically — judges love hearing why trendy hardware isn't the right solution for Goa's monsoon swells and heavy fishing nets.")

    # ============================================================
    # SLIDE 4 — PROPOSED SOLUTION (FLYWHEEL)
    # ============================================================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "03 · Proposed Solution", "UNTANGLE: One closed loop turning lost nets into funded recoveries.", 4)

    steps = [
        ("01", "PREDICT", TEAL,
         "Live physics + dark-vessel priors model 72h drift, reef/wreck snagging, and biofouling sinking across Goa + Malvan."),
        ("02", "REPORT", VIOLET,
         "Anonymous 1-tap loss pin sends a live 24h drift cone straight back to the fisher — helping recover their own ₹60k+ net."),
        ("03", "RETRIEVE", AMBER,
         "Auto-dispatches the cheapest safe crew: tourist/dolphin boats (floating), lifeguards (beaching), or divers (snagged)."),
        ("04", "FUND & RECYCLE", EMERALD,
         "Routes recovered gear to SHG washing → PA6/HDPE recyclers + issues Verified Credits for Goa resort CSR funding."),
    ]
    for i, (num, label, col, body) in enumerate(steps):
        x = Inches(0.65 + i * 3.06)
        add_rect(s4, x, Inches(1.85), Inches(2.75), Inches(3.25), fill_color=CARD, line_color=col, line_pt=1.2)
        add_pill(s4, x + Inches(0.20), Inches(2.10), Inches(0.62), Inches(0.30), num, color=col, bg=CARD_DARK)
        add_text(s4, x + Inches(0.20), Inches(2.58), Inches(2.35), Inches(0.45), label,
                 size=17, color=col, bold=True, font=FONT_HEAD)
        add_text(s4, x + Inches(0.20), Inches(3.15), Inches(2.35), Inches(1.70), body,
                 size=12, color=INK_DIM, line_spacing=1.4)
        if i < 3:
            add_text(s4, x + Inches(2.76), Inches(3.22), Inches(0.28), Inches(0.5), "▶",
                     size=18, color=INK_MUTED, align=PP_ALIGN.CENTER)

    # Central optimization anchor
    add_rect(s4, Inches(2.15), Inches(5.52), Inches(9.03), Inches(1.12), fill_color=CARD_DARK, line_color=TEAL, line_pt=1.1)
    add_text(s4, Inches(2.40), Inches(5.68), Inches(8.53), Inches(0.28),
             "ONE SHARED OPTIMIZATION METRIC ACROSS ALL FOUR STEPS",
             size=9.5, color=TEAL, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_text(s4, Inches(2.40), Inches(6.00), Inches(8.53), Inches(0.45),
             "Maximize   ₹ & Ecosystem Impact Recovered  ÷  (Litres of Diesel + Dive Risk Cost)",
             size=16, color=INK, bold=True, font=FONT_HEAD, align=PP_ALIGN.CENTER)
    add_footer(s4, "Every feature reinforces the same closed loop — no disconnected buzzwords, no unrequested hardware.")
    add_notes(s4, "Instead of feature soup, every module feeds one optimization metric: recovery value per litre of fuel and dive risk.")

    # ============================================================
    # SLIDE 5 — INNOVATION (4 BREAKTHROUGHS)
    # ============================================================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "04 · Innovation", "Four breakthroughs existing ghost-net tools don’t combine.", 5)

    inno = [
        ("01 · BI-DIRECTIONAL FORENSICS", "Forward Forecast + Reverse Hindcast", VIOLET,
         "Run the same particle engine forward (72h risk map) OR click any stranding beach — like Velsao–Mobor (101 cetacean strandings) — and rewind particles 5–7 days to isolate the probable origin corridor."),
        ("02 · 3-CLASS BIOFOULING PHYSICS", "The Time-to-Sink Cost Clock", CORAL,
         "Pelagic gillnets (wind-driven), bottom trawls (wreck-snagged), and biofouling ghost balls sink at different rates. Waiting turns a cheap surface pickup into a costly scuba dive & turtle entanglement trap."),
        ("03 · NEGATIVE-EVIDENCE BAYES", "“Checked — Empty” Updates Live", TEAL,
         "Most maps only accept positive pins. When a crew reports nothing found at Target #1, our Bayesian grid lowers that cell’s probability immediately and auto-reroutes the vessel to Target #2."),
        ("04 · GOA-NATIVE PSYCHOLOGY", "Selfish UX + Tourist-Boat Backhaul", AMBER,
         "Altruism fails; saving a ₹60k net drives reporting via 24h drift-back alerts. Floating nets route nearby dolphin-watching & water-sports boats (Goa’s 2025 Benaulim turtle rescue happened on one!)."),
    ]
    for i, (tag, head, col, body) in enumerate(inno):
        cx = i % 2
        cy = i // 2
        x = Inches(0.65 + cx * 6.15)
        y = Inches(1.62 + cy * 2.52)
        add_rect(s5, x, y, Inches(5.88), Inches(2.26), fill_color=CARD, line_color=BORDER)
        add_rect(s5, x, y, Inches(0.09), Inches(2.26), fill_color=col, line_color=None, radius=False)
        add_text(s5, x + Inches(0.28), y + Inches(0.22), Inches(5.35), Inches(0.28), tag,
                 size=9.5, color=col, bold=True, font=FONT_MONO)
        add_text(s5, x + Inches(0.28), y + Inches(0.54), Inches(5.35), Inches(0.42), head,
                 size=17, color=INK, bold=True)
        add_text(s5, x + Inches(0.28), y + Inches(1.02), Inches(5.35), Inches(1.08), body,
                 size=12, color=INK_DIM, line_spacing=1.38)

    add_footer(s5, "Differentiator: Solves why fishermen ignore apps, why waiting multiplies cost, and why blind searches waste fuel.")
    add_notes(s5, "Walk judges through the 4 innovations in 20 seconds: Reverse Hindcast, Biofouling Sinking Clock, Negative-Evidence Bayesian Reroute, and Tourist-Boat Opportunistic Backhaul.")

    # ============================================================
    # SLIDE 6 — TECHNICAL APPROACH & VERIFIED DATA
    # ============================================================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "05 · Technical Approach", "Real physics. Verified live APIs. Zero fake certainty.", 6)

    # Left: Equations & Pipeline
    add_rect(s6, Inches(0.65), Inches(1.56), Inches(5.55), Inches(4.02), fill_color=CARD, line_color=BORDER)
    add_text(s6, Inches(0.90), Inches(1.76), Inches(5.0), Inches(0.28),
             "VECTORIZED NUMPY LAGRANGIAN ENGINE", size=10, color=TEAL, bold=True, font=FONT_MONO)
    add_rect(s6, Inches(0.90), Inches(2.12), Inches(5.05), Inches(0.72), fill_color=CARD_DARK, line_color=TEAL, line_pt=0.7)
    add_text(s6, Inches(1.02), Inches(2.22), Inches(4.80), Inches(0.54),
             "v_net = c_s·v_curr + (α·f(t) + s)·v_wind(180°) + √(2Kh/Δt)·N(0,1)\nf(t)  = 1 / (1 + exp((age_days − τ_sink) / 2.2))",
             size=9.5, color=INK, font=FONT_MONO, line_spacing=1.35)
    add_text(s6, Inches(0.90), Inches(2.96), Inches(5.05), Inches(0.78),
             "• 3,600-particle ensemble runs in <1 second in NumPy\n• Direction-safe: current heading-TO, wind blowing-FROM (+180°)\n• Land-collision beaching + reef/wreck snag probability",
             size=10.5, color=INK_DIM, line_spacing=1.35)

    add_text(s6, Inches(0.90), Inches(3.92), Inches(5.0), Inches(0.28),
             "EXPECTED VALUE OF RECOVERY (EVR)", size=10, color=AMBER, bold=True, font=FONT_MONO)
    add_rect(s6, Inches(0.90), Inches(4.26), Inches(5.05), Inches(0.62), fill_color=CARD_DARK, line_color=AMBER, line_pt=0.7)
    add_text(s6, Inches(1.02), Inches(4.38), Inches(4.82), Inches(0.40),
             "EVR = [P(net) × kg × (Eco + Hazard) × Float(t)] ÷ OpCost",
             size=10.2, color=INK, bold=True, font=FONT_MONO)
    add_text(s6, Inches(0.90), Inches(4.96), Inches(5.05), Inches(0.52),
             "Wave >1.5 m shifts dispatch from boat → beach crew.\nChapora sandbar triggers high-tide exit gate via IOC marm.",
             size=10, color=INK_DIM, line_spacing=1.28)

    # Right: Verified API Table
    add_rect(s6, Inches(6.48), Inches(1.56), Inches(6.20), Inches(4.02), fill_color=CARD, line_color=BORDER)
    add_text(s6, Inches(6.72), Inches(1.76), Inches(5.7), Inches(0.28),
             "DATA SOURCES (HTTP-VERIFIED DEC 30–31, 2026)", size=10, color=EMERALD, bold=True, font=FONT_MONO)
    rows = [
        ("Open-Meteo Marine", "~9 km hourly currents, waves, MSL", "LIVE · No Auth", EMERALD),
        ("Open-Meteo Weather", "10 m wind speed / dir / gusts", "LIVE · No Auth", EMERALD),
        ("IOC marm (Mormugao)", "1-min observed tide gauge (GLOSS 281)", "LIVE · No Auth", EMERALD),
        ("GFW v3 (4Wings)", "AIS 0.01° + Sentinel-1 SAR dark vessels", "Free Token", AMBER),
        ("OBIS v3 Biodiversity", f"{meta['obis_total_in_bbox']:,} Goa turtle/coral/fish records", "LIVE · No Auth", EMERALD),
        ("GEBCO + NE Coastline", "~450 m depth + accurate Goa shoreline", "Open Download", TEAL),
        ("Reefs & Wrecks JSON", "Grande Is., S.S. Mary, Malvan (OSM=0!)", "Curated & Verified", TEAL),
    ]
    for i, (src, spec, st, col) in enumerate(rows):
        yy = Inches(2.14 + i * 0.48)
        if i % 2 == 0:
            add_rect(s6, Inches(6.66), yy - Inches(0.03), Inches(5.84), Inches(0.43), fill_color=CARD_DARK, line_color=None, radius=False)
        add_text(s6, Inches(6.76), yy + Inches(0.04), Inches(1.88), Inches(0.28), src, size=9.6, color=INK, bold=True)
        add_text(s6, Inches(8.62), yy + Inches(0.04), Inches(2.60), Inches(0.28), spec, size=8.8, color=INK_DIM)
        add_text(s6, Inches(11.18), yy + Inches(0.04), Inches(1.26), Inches(0.28), st, size=8.2, color=col, bold=True, font=FONT_MONO, align=PP_ALIGN.RIGHT)

    # Honesty banner
    add_rect(s6, Inches(0.65), Inches(5.80), Inches(12.03), Inches(0.95), fill_color=BG_ALT, line_color=AMBER, line_pt=0.9)
    add_text(s6, Inches(0.90), Inches(5.94), Inches(11.5), Inches(0.68),
             "DATA HONESTY GUARANTEE:  No live public Goa ghost-net sighting API exists today. Rather than faking sightings, we explicitly combine verified ocean physics + peer-reviewed loss priors (Richardson 2019/22; Daniel & Thomas 2022) + AIS blind-spot mitigation via Sentinel-1 SAR & Goa DoF fleet census.",
             size=10.8, color=INK, line_spacing=1.32)
    add_footer(s6, "Note: OSM Overpass returned 0 reefs/wrecks in Goa — caught early & replaced with verified static coordinates. Stormglass/WorldTides skipped (rate/cost limits).")
    add_notes(s6, "Judges check if teams actually tested APIs. Point out we caught that Overpass has 0 reefs/wrecks in Goa, and that we validated IOC marm live.")

    # ============================================================
    # SLIDE 7 — LIVE POC VISUAL WALKTHROUGH (REAL SCREENSHOTS!)
    # ============================================================
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "06 · Feasibility PoC Walkthrough", "Three real views tested on live Goa data — watch the 45s demo.", 7)

    panels = [
        (shot1, "1 · LIVE FORWARD DRIFT (72H)", "Real Open-Meteo currents + OBIS exposure + priority dispatch route.", TEAL),
        (shot2, "2 · REVERSE HINDCAST (120H)", "Velsao–Mobor rewind isolates probable shedding corridors.", VIOLET),
        (shot3, "3 · BIOFOULING DELAY CLOCK", "12h → 14d shift: floating drops, dive cost spikes.", CORAL),
    ]
    for i, (img_p, lbl, cap, col) in enumerate(panels):
        x = Inches(0.65 + i * 4.08)
        add_rect(s7, x, Inches(1.56), Inches(3.87), Inches(3.05), fill_color=CARD_DARK, line_color=col, line_pt=1.0)
        if img_p.exists():
            s7.shapes.add_picture(str(img_p), x + Inches(0.08), Inches(1.66), width=Inches(3.71))
        add_text(s7, x + Inches(0.10), Inches(3.90), Inches(3.67), Inches(0.26), lbl,
                 size=9.3, color=col, bold=True, font=FONT_MONO)
        add_text(s7, x + Inches(0.10), Inches(4.14), Inches(3.67), Inches(0.42), cap,
                 size=9.5, color=INK_DIM, line_spacing=1.2)

    # Bottom split: Validation Check + Demo Video Box
    add_rect(s7, Inches(0.65), Inches(4.86), Inches(6.10), Inches(1.88), fill_color=CARD, line_color=BORDER)
    add_text(s7, Inches(0.90), Inches(5.04), Inches(5.6), Inches(0.28),
             "LIVE POC SNAPSHOT (DEC 31, 2026) · SPATIAL CHECK", size=9.5, color=EMERALD, bold=True, font=FONT_MONO)
    add_text(s7, Inches(0.90), Inches(5.38), Inches(5.6), Inches(0.55),
             f"• Ocean State: {meta['ocean_mean_current_kn']} kn @ {round(meta['ocean_mean_current_dir_deg'])}°  |  Wave {meta['ocean_mean_wave_m']} m  |  Wind {meta['ocean_mean_wind_ms']} m/s\n• Spatial Overlap: {val['sites_within_top_risk_band']}/{val['documented_sites_checked']} documented Goa/Malvan sites ({val['hit_rate_pct']}%) inside top {val['top_band_sea_area_pct']}% band*",
             size=10.2, color=INK, line_spacing=1.35)
    add_text(s7, Inches(0.90), Inches(6.12), Inches(5.6), Inches(0.48),
             f"*Proximity check vs. known hotspots (not a randomized field trial).\nTop live target: {top_z['id']} → {top_z['actor']} from {top_z['home_jetty']} ({top_z['dist_nm']} nm, EVR {top_z['evr']}).",
             size=8.8, color=INK_DIM, font=FONT_MONO, line_spacing=1.28)

    add_rect(s7, Inches(6.98), Inches(4.86), Inches(5.70), Inches(1.88), fill_color=RGBColor(14, 34, 48), line_color=AMBER, line_pt=1.2)
    add_pill(s7, Inches(7.22), Inches(5.04), Inches(2.55), Inches(0.28), "▶ 91s LIGHT-MODE DEMO VIDEO", color=AMBER, bg=CARD_DARK)
    if shot4.exists():
        s7.shapes.add_picture(str(shot4), Inches(10.02), Inches(5.04), width=Inches(2.42))
    add_text(s7, Inches(7.22), Inches(5.44), Inches(2.68), Inches(0.75),
             "Includes Live Forward Drift, Reverse Hindcast, Delay-Cost Slider & Empty-Dive Reroute.",
             size=10, color=INK_DIM, line_spacing=1.25)
    add_text(s7, Inches(7.22), Inches(6.16), Inches(5.20), Inches(0.42),
             "Link: [Paste Unlisted YouTube / Loom / Drive URL]\nFile: demo-video/untangle_goa_buildathon_27_light.mp4",
             size=8.4, color=TEAL, font=FONT_MONO, line_spacing=1.28)
    add_footer(s7, "FAIR-PLAY LABEL: Pre-hackathon Round 1 data & physics feasibility PoC only. Full production codebase engineered fresh during the 36-hour sprint.")
    add_notes(s7, "Walk through the 3 real captures generated from live Goa Open-Meteo, IOC marm, and OBIS v3 data. Explicitly state the PoC is a Round 1 feasibility test and full engineering happens fresh during the 36-hour event.")

    # ============================================================
    # SLIDE 8 — TARGET USERS, ECONOMICS & POLICY
    # ============================================================
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "07 · Target Users & Unit Economics", "Every stakeholder wins financially — not just ecologically.", 8)

    users = [
        ("Fishermen", "2,758 active · 41 villages", "Daily snag warnings + 24h drift-back to rescue ₹60k+ lost nets; anonymous amnesty.", TEAL),
        ("Boats & Divers", "Tourist boats · Dive shops · Drishti", "Near-zero extra fuel backhauls, higher kg/dive, ±500 m beach alerts & fewer fouled props.", AMBER),
        ("SHGs & Recyclers", "TREE→Margao→Chennai · Bitumen roads", "Steady sorted PA6/HDPE stream modeled on Goa & Kerala Suchitwa Sagaram (>110 t).", EMERALD),
        ("Hotels, CSR & Govt", "Coastal resorts · Goa DoF · GWMC", "Verified Recovery Credits (GPS + hash + weigh-bridge) funding cleanups + SDG 14 audits.", VIOLET),
    ]
    for i, (role, sub, val_txt, col) in enumerate(users):
        x = Inches(0.65 + i * 3.06)
        add_rect(s8, x, Inches(1.58), Inches(2.85), Inches(2.15), fill_color=CARD, line_color=BORDER)
        add_rect(s8, x, Inches(1.58), Inches(2.85), Inches(0.07), fill_color=col, line_color=None, radius=False)
        add_text(s8, x + Inches(0.18), Inches(1.78), Inches(2.5), Inches(0.32), role, size=15, color=INK, bold=True)
        add_text(s8, x + Inches(0.18), Inches(2.10), Inches(2.5), Inches(0.26), sub, size=8.6, color=col, font=FONT_MONO)
        add_text(s8, x + Inches(0.18), Inches(2.44), Inches(2.5), Inches(1.16), val_txt, size=10.8, color=INK_DIM, line_spacing=1.34)

    # Value lift bar (visual economics!)
    add_rect(s8, Inches(0.65), Inches(3.98), Inches(12.03), Inches(1.42), fill_color=CARD_DARK, line_color=BORDER)
    add_text(s8, Inches(0.90), Inches(4.14), Inches(11.5), Inches(0.28),
             "SOLVING THE ₹0 BIOFOULED-NET TRAP  (INDICATIVE INDIA MARKET BENCHMARKS)", size=9.8, color=AMBER, bold=True, font=FONT_MONO)
    econ_boxes = [
        ("Raw Ghost Net", "₹0 – ₹15 / kg", "Sand, barnacles, mixed scrap", CORAL),
        ("Unwashed PA6", "₹35 – ₹60 / kg", "Dry end-of-life netting", AMBER),
        ("SHG-Washed PA6", "₹90 – ₹200+ / kg", "Sorted pelletizer feedstock", EMERALD),
        ("Goa Resort CSR Credit", "Closes Gap", "Pays fuel + wash before EPR law", TEAL),
    ]
    for i, (k, v, n, col) in enumerate(econ_boxes):
        bx = Inches(0.92 + i * 2.94)
        add_rect(s8, bx, Inches(4.50), Inches(2.68), Inches(0.74), fill_color=CARD, line_color=col, line_pt=0.9)
        add_text(s8, bx + Inches(0.14), Inches(4.56), Inches(2.4), Inches(0.22), k, size=9, color=INK_DIM, font=FONT_MONO)
        add_text(s8, bx + Inches(0.14), Inches(4.78), Inches(2.4), Inches(0.24), v, size=13, color=col, bold=True, font=FONT_MONO)
        add_text(s8, bx + Inches(0.14), Inches(5.02), Inches(2.4), Inches(0.20), n, size=8, color=INK_MUTED)
        if i < 3:
            add_text(s8, bx + Inches(2.70), Inches(4.70), Inches(0.22), Inches(0.32), "→", size=14, color=INK_MUTED, align=PP_ALIGN.CENTER)

    # Zero-Hardware Policy Hook
    add_rect(s8, Inches(0.65), Inches(5.64), Inches(12.03), Inches(1.12), fill_color=RGBColor(10, 38, 44), line_color=TEAL, line_pt=0.9)
    add_text(s8, Inches(0.90), Inches(5.80), Inches(11.5), Inches(0.26),
             "ZERO-HARDWARE GOA POLICY HOOK  (NO $1,400 BUOYS NEEDED)", size=9.5, color=TEAL, bold=True, font=FONT_MONO)
    add_text(s8, Inches(0.90), Inches(6.08), Inches(11.5), Inches(0.56),
             "Goa DoF’s 50% Gill Net Subsidy (₹30k Gen / ₹40k SC-ST) already requires an authorized-dealer GST invoice. Attaching a free QR Net-Lot ID (polymer: PA6 vs HDPE) works seamlessly alongside GMFRA’s Aug 2026 berthing-pass & transponder rules.",
             size=11.4, color=INK, line_spacing=1.32)
    add_footer(s8, "Sources: IndiaMART/Scrapo scrap ranges; NGO coastal buybacks; Kerala Suchitwa Sagaram; Goa DoF Subsidy Rules; GMFRA 7th (2023) & 8th (Aug 2026) Amendments.")
    add_notes(s8, "Emphasize that waiting 5 years for Parliament to add fishing gear to India's EPR law isn't realistic — Goa coastal resort CSR credits bridge the fuel + washing gap right now.")

    # ============================================================
    # SLIDE 9 — TECH STACK & 36-HOUR BUILD PLAN
    # ============================================================
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_header(s9, "08 · Tech Stack & 36-Hour Plan", "Lean, zero-blocker stack — scoped to actually ship live by Hour 36.", 9)

    # Stack strip
    add_rect(s9, Inches(0.65), Inches(1.56), Inches(12.03), Inches(0.92), fill_color=CARD, line_color=BORDER)
    stack_items = [
        ("BACKEND / PHYSICS", "Python · FastAPI · NumPy", TEAL),
        ("FRONTEND / GIS", "React · TS · MapLibre / Deck.gl", VIOLET),
        ("DATA & CACHING", "Open-Meteo · IOC · GFW · OBIS · JSON", AMBER),
        ("OPTIMIZATION", "EVR Heuristic · H3 Hex · Bayes", EMERALD),
    ]
    for i, (k, v, col) in enumerate(stack_items):
        sx = Inches(0.88 + i * 2.95)
        add_text(s9, sx, Inches(1.70), Inches(2.72), Inches(0.24), k, size=8.5, color=col, bold=True, font=FONT_MONO)
        add_text(s9, sx, Inches(1.96), Inches(2.72), Inches(0.36), v, size=11.5, color=INK, bold=True)

    # 36h Gantt Table
    phases = [
        ("H00 – H06", 0.0, 6/36, "Data Ingestion & Cache", "Live Open-Meteo, IOC marm, GFW/SAR, GEBCO, OBIS + verified reef GeoJSON", "Data / Backend", TEAL),
        ("H06 – H16", 6/36, 10/36, "Physics & Bayes Engine", "Bi-directional NumPy drift, 3-class biofouling, snag check & negative evidence", "Physics / ML", VIOLET),
        ("H16 – H24", 16/36, 8/36, "Interactive GIS & Routing", "MapLibre/Deck.gl layers, EVR multi-actor dispatch, wave/tide gates, region switch", "Frontend / GIS", AMBER),
        ("H24 – H30", 24/36, 6/36, "UX, Ledger & Backtest", "Delay-Cost slider, 1-tap fisher drift-back modal, ₹/kg CSR ledger, hit-rate metrics", "Full-Stack", EMERALD),
        ("H30 – H36", 30/36, 6/36, "Hardening & Demo Prep", "Offline cache failover, edge-case testing, honest caveats, live pitch rehearsal", "All Members", CORAL),
    ]
    for idx, (win, start_f, dur_f, title, desc, owner, col) in enumerate(phases):
        yy = Inches(2.74 + idx * 0.62)
        add_rect(s9, Inches(0.65), yy, Inches(12.03), Inches(0.54), fill_color=CARD_DARK if idx % 2 == 0 else CARD, line_color=BORDER, line_pt=0.5)
        add_text(s9, Inches(0.80), yy + Inches(0.14), Inches(1.15), Inches(0.26), win, size=9.2, color=col, bold=True, font=FONT_MONO)
        add_text(s9, Inches(1.98), yy + Inches(0.13), Inches(2.25), Inches(0.28), title, size=10.5, color=INK, bold=True)
        add_text(s9, Inches(4.24), yy + Inches(0.14), Inches(5.30), Inches(0.26), desc, size=9.0, color=INK_DIM)
        # Mini Gantt bar
        bar_x = Inches(9.62 + start_f * 1.80)
        bar_w = Inches(max(0.22, dur_f * 1.80))
        add_rect(s9, Inches(9.62), yy + Inches(0.20), Inches(1.80), Inches(0.14), fill_color=RGBColor(24, 42, 54), line_color=None, radius=False)
        add_rect(s9, bar_x, yy + Inches(0.20), bar_w, Inches(0.14), fill_color=col, line_color=None, radius=False)
        add_text(s9, Inches(11.50), yy + Inches(0.14), Inches(1.06), Inches(0.26), owner, size=8.0, color=INK_DIM, font=FONT_MONO, align=PP_ALIGN.RIGHT)

    # Strict scope cut line
    add_rect(s9, Inches(0.65), Inches(5.96), Inches(5.88), Inches(0.84), fill_color=RGBColor(10, 42, 36), line_color=EMERALD, line_pt=0.9)
    add_text(s9, Inches(0.85), Inches(6.08), Inches(5.5), Inches(0.62),
             "✓  BUILT LIVE IN 36H:   Real APIs · Bi-directional drift · Bayesian reroute · EVR route optimizer · Delay-Cost slider · Region switcher",
             size=9.8, color=INK, line_spacing=1.3)

    add_rect(s9, Inches(6.80), Inches(5.96), Inches(5.88), Inches(0.84), fill_color=CARD_DARK, line_color=INK_MUTED, line_pt=0.9)
    add_text(s9, Inches(7.00), Inches(6.08), Inches(5.5), Inches(0.62),
             "◎  MOCKED / PHASE 2:   WhatsApp Business webhook (in-app simulator) · Real payments · Sentinel-2 MARIDA ML & echo-sounder snag uploads",
             size=9.8, color=INK_DIM, line_spacing=1.3)
    add_footer(s9, "Why custom NumPy? Avoids Windows Conda/GDAL/OpenDrift build failures during a 36h offline sprint while running 10k+ particles in <1 sec.")
    add_notes(s9, "Judges love seeing an explicit Built-Live vs Phase-2 cut line — it proves realistic engineering judgment.")

    # ============================================================
    # SLIDE 10 — SCALABILITY, LIMITS & CLOSING
    # ============================================================
    s10 = prs.slides.add_slide(blank)
    set_bg(s10)
    add_header(s10, "09 · Scalability & Next Steps", "Built for Goa’s 104 km coast. Ready for any coastline in India.", 10)

    # Left: Rollout ladder
    add_rect(s10, Inches(0.65), Inches(1.60), Inches(5.85), Inches(3.85), fill_color=CARD, line_color=BORDER)
    add_text(s10, Inches(0.90), Inches(1.80), Inches(5.3), Inches(0.28),
             "PLUGGABLE COASTLINE ARCHITECTURE", size=10, color=TEAL, bold=True, font=FONT_MONO)
    rollout = [
        ("PHASE 1 (NOW)", "Goa + Malvan (Konkan Corridor)", "15.8 t + 4.0 t verified anchors · compact compute", TEAL),
        ("PHASE 2 (PRESET)", "Tamil Nadu — Gulf of Mannar / Palk Bay", "16.2 t debris (2023–25) · Dugong Reserve seagrass", AMBER),
        ("PHASE 3 (SCALE)", "Karnataka · Kerala · Odisha", "Netrani reefs · Suchitwa Sagaram · Rushikulya (41% ALDFG)", VIOLET),
        ("PILOT PARTNERS", "Institutional Fit in Goa", "CSIR-NIO · ReefWatch Benaulim · TREE/ICG · Goa DoF · GWMC", EMERALD),
    ]
    for i, (ph, loc, sub, col) in enumerate(rollout):
        yy = Inches(2.22 + i * 0.78)
        add_pill(s10, Inches(0.90), yy, Inches(1.48), Inches(0.28), ph, color=col, bg=CARD_DARK)
        add_text(s10, Inches(2.52), yy - Inches(0.02), Inches(3.75), Inches(0.26), loc, size=11, color=INK, bold=True)
        add_text(s10, Inches(2.52), yy + Inches(0.24), Inches(3.75), Inches(0.28), sub, size=9.2, color=INK_DIM)

    # Right: Honest limitations & mitigation
    add_rect(s10, Inches(6.80), Inches(1.60), Inches(5.88), Inches(3.85), fill_color=CARD, line_color=BORDER)
    add_text(s10, Inches(7.05), Inches(1.80), Inches(5.3), Inches(0.28),
             "HONEST LIMITATIONS & MITIGATIONS", size=10, color=CORAL, bold=True, font=FONT_MONO)
    limits = [
        ("~9 km Ocean Grid", "Misses tight Mandovi/Zuari estuarine plumes.\n→ Phase 2: couple CMEMS + INCOIS HF Radar & diver logs."),
        ("AIS Blind Spot", "Small artisanal boats (<12–15 m) rarely broadcast AIS.\n→ Mitigated via Sentinel-1 SAR + Goa DoF fleet census."),
        ("Cold-Start Sightings", "No public real-time Goa ghost-net feed exists yet.\n→ Solved via self-interest drift-back pin + backtest."),
        ("Field Validation", "Spatial overlap ≠ randomized recovery trial.\n→ Run 60-day pilot w/ ReefWatch & local dive shops."),
    ]
    for i, (t, d) in enumerate(limits):
        yy = Inches(2.22 + i * 0.78)
        add_text(s10, Inches(7.05), yy, Inches(1.78), Inches(0.28), t, size=10, color=AMBER, bold=True, font=FONT_MONO)
        add_text(s10, Inches(8.88), yy, Inches(3.58), Inches(0.62), d, size=9.2, color=INK_DIM, line_spacing=1.25)

    # Closing banner
    add_rect(s10, Inches(0.65), Inches(5.72), Inches(12.03), Inches(1.06), fill_color=RGBColor(10, 42, 48), line_color=TEAL, line_pt=1.3)
    add_text(s10, Inches(0.95), Inches(5.88), Inches(11.4), Inches(0.42),
             "Turn every lost net from an invisible killer into a tracked, routed, funded recovery.",
             size=19, color=INK, bold=True, align=PP_ALIGN.CENTER)
    add_text(s10, Inches(0.95), Inches(6.34), Inches(11.4), Inches(0.28),
             "[Team Name]   ·   [Contact Email]   ·   [GitHub Repo]   ·   [45s PoC Demo Video QR/URL]",
             size=10, color=TEAL, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_footer(s10, "Goa Buildathon ’27 · Round 1 Idea Submission  ·  Original work — full app built fresh during the 36-hour sprint")
    add_notes(s10, "Close strong and calm: Goa-first, nationally pluggable, scientifically honest, and financially self-sustaining.")

    prs.save(str(OUT_PPTX))
    print(f"Saved {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} KB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
