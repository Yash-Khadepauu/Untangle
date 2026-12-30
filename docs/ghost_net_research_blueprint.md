# Ghost Net Probabilistic Mapping — Research Validation & Goa Buildathon ’27 Blueprint

> [!CAUTION]
> **URGENT DEADLINE ALERT:** Today is **Dec 30, 2026**. Verified listings for **Goa Buildathon ’27** (`goabuilds.com` / Devfolio / Unstop) show the **Round 1 application/PPT deadline is Dec 31, 2026** (event dates: **Jan 16–17, 2027**, South Goa, 36-hour offline sprint, teams of 2–4, live prototype required). Double-check the live registration link immediately.

---

## 1. Executive Verdict

| Core Question | Verdict | Confidence | One-Line Evidence |
| :--- | :---: | :---: | :--- |
| **Is the problem real in Goa?** | **YES (Strong)** | High | **15,818.11 kg (15.8+ t)** ghost nets recovered in Goa (Mar 2024–Dec 2026; est. **>5,000 kg** remaining). **#1 beach litter density in India** (205.75 g/m², **36.5% fishing gear**). **1,683** megafauna strandings (2021–2025). |
| **Is it feasible in 36 hours (can data be accumulated)?** | **YES — with a hybrid stack** | High | **No live GPS ghost-net log API exists for Goa.** Instead, **Open-Meteo Marine + Weather API** (verified live, no auth), **IOC Mormugao tide gauge**, **GFW v3** fishing effort + SAR, **GEBCO** bathymetry, **OBIS v3** biodiversity (17,258 Goa records), and **peer-reviewed loss priors** let you build a scientifically credible probabilistic drift + snag simulator in <4 hours. |
| **Is the original idea differentiated enough to win?** | **Not as originally worded — needs 3 upgrades** | High | Basic "report lost net + current map + retrieval routes" overlaps GGGI Ghost Gear Reporter and prior hackathons. To win, add **(1) AIS Blind-Spot Uncertainty Modeling**, **(2) Zero-Hardware Subsidy/GST-Invoice Net Tagging**, and **(3) Biofouled Net → Buyback/Recycling Routing** (closing India's EPR gap). |
| **Which geography should you pick?** | **Goa + Malvan (Konkan Corridor)** | High | ~135+ km contiguous belt (**15.8 t** Goa + **3–4 t** Malvan verified anchors), small enough to compute fast in 36h, plus a **pluggable `region` switcher** (e.g., Gulf of Mannar/Palk Bay) to prove scalability. |

---

## 2. Problem Validation: Ghost Nets, Animal Deaths & Pollution in Goa

### 2.1 Verified Goa Evidence
- **Active Ghost Net Recovery (Mar 2024 – Dec 2026):** The Goa Ghost Net Recovery Programme (**TREE Foundation + Indian Coast Guard + Eicher Group Foundation**) recovered **15,818.11 kg (~15.8 tonnes)** of ghost nets. Programme Coordinator Infinita Miranda estimated **>5,000 kg** still remains on Goa's coastline and seabed (*O Heraldo*, Dec 16 & 24, 2026). Hotspots: **Cutbona jetty**, **Benaulim**, and growing demand at **Baga**. Single scuba dives at **Grande Island / *S.S. Mary* wreck / Bogmalo** routinely pull **100–200 kg**.
- **Adjacent Konkan Proof (Malvan / Sindhudurg, MH):** Vanashakti (*Sagarshakti*), MPCB, FSI & divers removed **>4,020 kg** from coral/seabed zones near Sindhudurg Fort (~3,000 kg in earlier seasonal phases; 650 kg in one sweep to 30 ft).
- **Highest Beach Litter Density in India:** CMFRI survey (Kaladharan et al., *JMBAI*, 2017) recorded **205.75 g/m²** on Goa beaches (>4× national average). **Nylon ropes, fishnet pieces & lines were #1 by weight at 36.5% (75.67 g/m²)**, ahead of glass (32.87%) and general plastics (~12%).
- **Microplastics in Goa Estuaries:** CSIR-NIO Goa (Dr. Mahua Saha & team) found **53.02%–94.61%** of Mandovi estuary surface-sediment microplastics are **fibers** (attributed to synthetic fishing nets/ropes + domestic wastewater), plus microplastics in commercial fish/shellfish in the Sal & Mandovi–Zuari estuaries.
- **Marine Megafauna Deaths & Strandings:**
  - **1,683 total strandings (2021–2025):** Goa Marine Stranding Project (Forest Dept, Drishti Marine, ReefWatch O.A.S.I.S., Terra Conscious) — **852 sea turtles**, **461 cetaceans**, **375 seabirds** *(note: taxa figures overlap across summaries)*.
  - **167 marine mammal strandings (Apr 2024 – Dec 2025):** Wildlife Institute of India (WII) baseline survey reported Dec 23, 2026 — **96 Indian Ocean humpback dolphins** (Endangered / Schedule I) and **61 Indo-Pacific finless porpoises** (**128 South Goa vs 39 North Goa**; **Velsao–Varca–Mobor alone = 101, or 61.2%**).
  - **Turtles & Whale Sharks:** Documented Olive Ridley entanglements at **Agonda, Morjim, Mandrem, Benaulim, Colva**. Goa Govt + WTI offer up to **₹75,000 compensation** for fishermen cutting nets to free trapped whale sharks (*Dev Mori*).
- **West Coast Gear-Loss Rate (Regional Proxy):** Daniel & Thomas (*Ocean Science Journal*, 2022, Kerala — explicitly citing shared west-coast drivers with Goa & Maharashtra) measured **~21% of fishing gear becoming ALDFG annually** (**11.6% lost, 7.5% abandoned, 2.3% discarded**). Separately, FAO/ICAR-CIFT (*Circular 1204*) found **24.8% gear weight lost/vessel/year** across Indian gillnet/trammel fisheries, hitting ~1/3 of a motorized vessel owner's annual income.

> [!WARNING]
> **Data Honesty — What NOT to Claim on Your Slides**
> There is **no published Goa-only**: (1) % annual gear-loss rate (cite Kerala/FAO as west-coast proxies), (2) causal split of *ghost net* vs *active bycatch* vs *vessel strike* in the 1,683 or 167 stranding totals, (3) INR estimate of lost catch or propeller damage in Goa, or (4) post-2017 replication of Kaladharan's 36.5% beach-debris ratio. Judges reward naming your proxies and data gaps honestly!

---

## 3. Goa Fishing Geography, Nets, Seasons & Suppliers
*(Answering: "Goa mai konsa area mai kitna fishermen net use karta hai aur kab" + "different nets lost" + "selling of net in which area")*

### 3.1 Statewide Baseline & Fleet (Goa DoF & CMFRI 2016)
*Note: India's fully digital **Marine Fisheries Census 2025** (`VyAS Bharat`/`VyAS Sutra`) launched late 2025; Goa district-level splits are not yet publicly disaggregated.*

| Metric | Total Goa | South Goa | North Goa |
| :--- | :---: | :---: | :---: |
| Coastline | ~104–105 km | — | — |
| Marine Fishing Villages | 41 | 23–25 | 16–18 |
| Fish Landing Centres | 32 (7 major jetties + 28 ramps) | 20 | 12 |
| Fisherfolk Households / Population | 2,986 / 12,651 | 1,966 (~66%) / 8,097 (~64%) | 1,020 (~34%) / 4,554 (~36%) |
| Active Fishermen | 2,758 | — | — |
| **Mechanized Fleet** | **~845–856** | ~63% of trawlers | ~37% of trawlers |
| ↳ Trawlers / Purse-Seiners / Dual | ~429–450 / ~347–357 / 59 | — | — |
| **Motorized Canoes** (OBM/IBM) | **1,909** | — | — |
| **Non-Motorized Canoes** (*rampon*) | **318** | — | — |

### 3.2 Where Boats Operate (Major Jetties & Artisanal Zones)
| Hub / Zone | District (River/Belt) | Fleet Profile | Notable Issue / Snag Risk |
| :--- | :--- | :--- | :--- |
| **Cutbona** | South / Salcete (Sal R.) | Largest South Goa hub (~270–400 peak trawlers) | Major ghost-net accumulation hub; South Goa stranding belt nearby |
| **Malim** | North / Bardez (Mandovi R.) | Primary North Goa hub (~200–350 vessels) | High traffic; ~125 large trawlers/purse seiners + 100+ smaller |
| **Vasco (Khariwada)** | South / Mormugao | Heavy trawler hub | Severe congestion on ~75 m jetty; close to **Grande Island** wrecks |
| **Chapora** | North / Bardez | ~75 registered vessels + canoes | Severe river-mouth sandbar restricts transit to high tide |
| **Betul / Talpona / Cortalim** | South (Sal / Canacona / Zuari) | ~30+ mech. (Betul) + canoes, stake-nets | Exact per-jetty splits not published by Goa DoF |
| **Colva / Benaulim** | South / Salcete | Strongest *rampon* (shore-seine) beach unions | Historic ghost-net dumping/drift; Benaulim O.A.S.I.S. rescue hub |
| **Calangute / Baga / Dona Paula** | North / Bardez–Tiswadi | Artisanal *ramponkar*, inshore line/canoe | Rising ghost-net cleanup demand at Baga |

### 3.3 Gear Types, Costs, Lifespan & Loss Profile
| Gear / Material | Users & Target | Typical Price (India) | Lifespan | Ghost-Net Loss Risk |
| :--- | :--- | :--- | :--- | :--- |
| **Gillnet** (drift / bottom-set) | Motorized & artisanal canoes; kingfish, pomfret, mackerel | Mono Nylon: **₹350–550/kg**; Multi: **₹200–350/kg**; Subsidized unit: **₹60k–80k** | Mono: 6–18 mo; Multi: 1–3 yr | **Highest** — passive, nearly invisible; ~24.8% weight/vessel/yr lost in Indian gillnet studies |
| **Trawl Net** (HDPE / *disco* net) | Mechanized trawlers; prawns, squid, demersal | HDPE raw: **₹170–300/kg**; rigged: **₹1.5L–10L+** | 2–5 yr (patched) | **High impact** — heavy snagging on wrecks/reefs (**Grande Island**) |
| **Purse Seine / Ring Seine** | Mechanized; mackerel & sardine shoals | Rigged: **₹1.5L–10L+** (up to ₹25–50L for huge setups) | 3–5 yr | Moderate-high during fast hauling near rocks / illegal nearshore sweeps |
| **Shore Seine (*Rampon*)** | Non-motorized beach teams | Custom nylon/multi wall (subsidy up to ₹50k) | Multi-year | Low abandonment; frequently torn by trawlers encroaching inside **5 km zone** |
| **Cast/Stake Nets & Traps (*Koblim*)** | Estuarine (Zuari, Mandovi, Sal, Chapora) | Artisanal, state-subsidized | 1–3 yr | Lost during tidal surges / monsoon siltation |
| **LED Attractors / Bull Trawling** | **BANNED** (GMFRA) | Illegal | — | Illegal nets sometimes dumped mid-sea during patrols |

### 3.4 Seasonal Calendar — When Fishermen Fish & When Nets Are Lost
- **61-Day Monsoon Fishing Ban:** **June 1 – July 31** annually (uniform West Coast ban for mechanized vessels; traditional non-motorized & ≤10 HP OBM gillnet boats exempt nearshore).
- **Peak Fishing Seasons** *(Goa DoF 2023–24 reported 126,990 t marine landings vs CMFRI stratified 31,510 t — note this divergence if quoting landings!)*:
  - **Indian Mackerel (*Bangdo*):** **Oct–Mar** (heavy Aug–Sep post-monsoon); 50,213 t (DoF 23–24)
  - **Sardines (*Tarlo*):** **Aug–Jan**; 18,022 t (DoF 23–24)
  - **Prawns (*Sungtam*):** **Sep–Dec & Feb–May**; 6,549 t (DoF 23–24)
  - **Kingfish (*Visvon*):** **Oct–Feb/Mar** | **Squid/Cuttlefish (*Manki*):** **Sep–May**
- **Peak Net-Loss Windows:**
  1. **Pre-monsoon cyclones (May–Jun):** e.g., Cyclone Tauktae (May 2021) caused ₹146 Cr total Goa losses.
  2. **Monsoon rough seas (Jun–Aug):** Residual drifting/beaching on tourist & nesting beaches.
  3. **Post-ban crowding & gear conflict (Sep–Dec):** Mechanized trawlers/purse seiners clashing with *ramponkars* inside the 5 km zone.
  4. **Turtle Nesting Overlap (Nov–Apr):** Morjim, Mandrem (North), Agonda, Galgibaga (South).

### 3.5 Net Sales, Repair Hubs & Recent Goa Laws (Huge Innovation Hook!)
- **Goa Net Retail/Repair Clusters:** Formal shops cluster inland rather than at the jetties — **Mapusa** (North: *Marine Fabrics* [Garware stockist], *Nakwa Enterprises*, *Devudu Fish Nets*, *Mandovi Fisheries*, *Nest Of Nets*), **Margao** (South: *D. V. Ghodge & Bros*, *Hind Fishing Shop*, *Panchaganga Jali Centre*, *Om Fishing Net*), **Vasco** (*Manisha Sapthjal Traders*), plus Panaji hardware & jetty mending yards.
- **Regional Wholesale & Manufacturers:** **Garware Technical Fibres** (Pune), **Tufropes**, **SRF Ltd**; neighboring supply depots in **Malpe, Mangalore, Karwar, Ratnagiri, Kochi, Veraval**.
- **Point-of-Sale Tagging Status:** **ZERO mandatory net tagging/serialization exists in India today.**
- **Two Game-Changing Goa Hooks:**
  1. **Goa DoF 50% Gill Net Subsidy** (capped ₹30k Gen / ₹40k SC-ST, once every 4 yrs) **already requires an authorized-dealer GST invoice** → zero-hardware opportunity to attach a **digital Net ID / QR** at subsidy approval!
  2. **GMFRA 7th Amendment (Jan 2023) & 8th Amendment (Aug 2026):** **Mandatory licensing** for almost all nets (₹50,000 fine for unregistered gear/LEDs); **mandatory AIS/satellite transponders/VTMS**, VHF, GPS, SAR beacons, **strict berthing/fishing-pass control at notified jetties**, and **square-mesh cod ends**!

---

## 4. Recycling Economics, India's EPR Gap & Why Existing Apps Fail

### 4.1 The Biofouled Net Economic Trap
| Polymer / Condition | Market Price (INR/kg) | Reality for Ghost Nets |
| :--- | :---: | :--- |
| **Virgin commercial net** | ₹400–₹1,250+/kg | High replacement pain for small fishers |
| **Cleaned / washed Nylon (PA6)** | **₹90–₹200+/kg** | Profitable **only after** stripping, sorting & pressure-washing |
| **Unwashed Nylon (PA6)** | **₹35–₹60/kg** | Standard dry end-of-life net scrap |
| **HDPE/PP mono (raw → baled)** | **₹40–₹60 → ₹70–₹100/kg** | Lower margin than PA6 nylon |
| **Ocean-retrieved biofouled ghost net** | **₹0 to negative** | Sand/barnacles/shells add dead weight, dull shredder blades, mix polymers, and contain lead lines/hooks! Typical NGO buybacks pay ~**₹15/kg** nominal rate. |

- **India's Recycling Proof Points:**
  - **Goa (TREE Foundation + EGF + Coast Guard):** Recovers nets → routed via **Margao recyclers → Chennai** pelletizers (motorbike parts).
  - **Kerala (*Suchitwa Sagaram* / Haritha Karma Sena):** **>110 t** recovered marine plastic/nets; shredded granules mixed into **bitumen roads** (cuts road cost ~8–10%/km).
  - **Envalior (ex-DSM) *Akulon RePurposed*:** Sources coastal Indian ghost nets into PA6 engineering pellets.
  - **TN (Vedhalai SHGs) & Karnataka (ReefWatch Kundapura/Honnavara):** Community buyback + women's SHG cleaning/sorting centers.
  - **Digital Rails:** **Recykal** (20k–50k MT/mo dry waste/EPR marketplace) & **Plastics For Change** (OBP fair-trade collection).
- **Critical Policy Loophole:** India's **Plastic Waste Management Rules (2016, 2022, 2026) & CPCB EPR Portal strictly cover *plastic packaging* only**. **Commercial fishing gear is legally excluded** — net manufacturers have **zero mandatory EPR take-back obligation**.

### 4.2 Competitor Matrix (Originality & Anti-Plagiarism Check)
| Existing Solution | Approach | Cost / Model | Key Gap vs. Goa Buildathon Opportunity |
| :--- | :--- | :--- | :--- |
| **GGGI Ghost Gear Reporter** | Crowdsourced mobile GPS log | Free | Passive self-reporting; low fisher adoption; no drift prediction or recycling loop |
| **WWF GhostNetZero** (Feb 2025) | Azure AI (DeepLabV3) on 600 kHz side-scan sonar | Microsoft + Accenture | Requires expensive `.xtf` sonar surveys; seabed only (mostly Baltic/EU) |
| **NETTAG+ (*MyGearTag*)** | 500 g acoustic transponder + AUV | €2.18M EU grant | Far too expensive for artisanal Indian boats |
| **Blue Ocean Gear** | Satellite/GPS smart buoy | **~$1,400 USD/unit** | Prohibitive cost for Goa canoes/small trawlers |
| **MSSRF / INCOIS *Fisher Friend*** | Mobile app w/ ghost gear tab | Govt/NGO | Reporting silo; no ensemble drift/snag map or wash-to-recycle chain |
| **2016 Fishackathon Winners** | Photo + GPS pin logger | Hackathon | Basic GPS logging apps are **overdone** — do not pitch just a reporter app! |

**Why Existing Tools Fail Fishermen:** (1) Fear of fines/blame, (2) Negative unit economics (fuel/time cost + ₹0 for biofouled nets), (3) Clunky multi-field deck UX, (4) Reports vanish into data silos with no cleanup dispatch or payout.

---

## 5. Verified Live Data & APIs (Zero-Blocker 36-Hour Tech Stack)

All APIs marked **LIVE** were HTTP-tested on **2026-12-30/31** against Goa (`14.8–15.8°N, 73.4–74.2°E`).

| Layer | Source | Auth / Tier | Verified Status & Exact Spec |
| :--- | :--- | :--- | :--- |
| **Currents, Waves, Tides** | **Open-Meteo Marine API** | **Free, No Auth** | **LIVE** (`~0.083° / ~9 km`, hourly, batch multi-coord arrays). Returns `ocean_current_velocity`, `ocean_current_direction`, `wave_height`, `wave_direction`, `wave_period`, `sea_level_height_msl`. |
| **Wind Vector** | **Open-Meteo Weather API** | **Free, No Auth** | **LIVE** (`wind_speed_10m`, `wind_direction_10m`, `wind_gusts_10m`). *Flip dir 180° for drift!* |
| **Observed Tide Validation** | **IOC Sea Level (`marm`)** | **Free, No Auth JSON** | **LIVE** — **Mormugao / GLOSS 281** (operated by INCOIS), 1-min pressure-sensor sea level. Subtract rolling mean for tidal anomaly. |
| **Industrial Fishing Effort** | **Global Fishing Watch v3 (`4Wings`)** | Free Signup Token (`CC BY-NC 4.0`) | `public-global-fishing-effort:latest` (`0.01°` high-res!) + **`public-global-sar-presence`** (Sentinel-1 radar — **critical to catch dark artisanal vessels missing from AIS!**). Cache snapshot locally for demo reliability. |
| **Ocean Archive (Backup)** | **Copernicus Marine (CMEMS)** / **NOAA ERDDAP `jplOscar`** | Free Token / No Auth | CMEMS gives 3-hr Stokes drift + 50 depth levels (`WAV_001_027`, `PHY_001_024`); `jplOscar` **LIVE** (coarse 37 km, climatology only). |
| **Bathymetry & Landmask** | **GEBCO 2024/25** + **Natural Earth 1:10m** | Free Download | `~450 m` GeoTIFF/NetCDF subset for snag-depth & beaching collision mask. |
| **India EEZ Boundary** | **Marine Regions WFS (`mrgid=8480`)** | **Free, No Auth GeoJSON** | **LIVE** — returns exact Indian EEZ polygon. |
| **Biodiversity Exposure** | **OBIS API v3** | **Free, No Auth JSON** | **LIVE** — **17,258 occurrence records** inside Goa bbox (corals, turtles, reef fish) for ecological risk weighting! |
| **Reefs & Wrecks Warning** | **OSM Overpass API** | Free, No Auth | **LIVE — returns 0 reefs/wrecks in Goa!** Use a manually verified static GeoJSON (Grande Island `15.3489°N, 73.7725°E`, St. George's, Sail Rock, *S.S. Mary* / Suzy's Wreck, Davy Jones Locker, Uma Guma) double-checked on satellite view. |
| **Skip for 36h** | Stormglass, WorldTides, Protected Planet API v4, GGGI Portal | Paid / Slow Approval | Free caps too low (Stormglass: 10 req/day) or manual approval delays. |

---

## 6. Recommended Project Concept: **"UNTANGLE"** *(or "MatsyaGuard" / "GhostNet Konkan")*

> **One-Line Pitch:** *A Goa-first probabilistic ghost-net accumulation, zero-hardware net traceability, and circular-recovery routing platform—combining live Arabian Sea physics, satellite dark-vessel detection, and WhatsApp-simple fisher incentives to turn a ₹0 marine hazard into prioritized recoveries and recycled polymer feedstock.*

### What Makes It Genuinely Original (4 Integrated Pillars)
1. **Probabilistic Drift + Snag + AIS Blind-Spot Engine** *(Core Tech — 36h live demo!)*
   - Custom **vectorized Python/NumPy Lagrangian particle simulator** (~80–120 lines; zero Conda/OpenDrift Windows pain; runs 10,000+ particles in <1 sec).
   - **Advection physics:** `u_total = u_current + w_f * u_wind_180° + u_stokes_approx + eddy_diffusion` over a live cached **Open-Meteo** grid, validated against the live **IOC Mormugao tide gauge**.
   - **Weighted Release Priors (NO fake random dots!):** `P(loss)` = **GFW AIS fishing hours** + **SAR dark-vessel density** (fixing the small-boat blind spot!) + **Goa DoF/CMFRI fleet & jetty weights** (Cutbona, Malim, Vasco, Chapora) × **Richardson/Daniel & Thomas gear-loss priors** × **season multiplier** (monsoon/post-ban).
   - **Snag & Impact Weighting:** Reef/wreck collision probability (GEBCO depth + verified Grande Island/Malvan reefs) + **OBIS biodiversity sensitivity** (turtles/dolphins/corals) → produces **Priority Retrieval Zones** (H3 hexes / KDE heatmap) *with explicit uncertainty bands*!
2. **Retrieval Route Optimizer**
   - Given a boat/dive vessel's home jetty (**Cutbona / Malim / Vasco / Malvan**), fuel/time budget, and tidal window (especially Chapora sandbar!), generates an optimal multi-hotspot **retrieval route** (*Orienteering Problem* heuristic) prioritizing *expected kg × ecological impact ÷ fuel distance*.
3. **Anonymous, Zero-Friction Reporting + Subsidy-Invoice Digital Tag**
   - **No clunky app install or blame risk:** Anonymous **WhatsApp-style 2-tap / voice bot mock** (Konkani/Marathi/Hindi/English concept) where fishermen drop a snag pin or photo **without fear of fines** — boosting confidence in nearby H3 cells via Bayesian probability update!
   - **Zero-Hardware Traceability (Policy Hook):** Taps **Goa DoF's existing 50% Gill Net subsidy GST-invoice flow** (plus GMFRA 2026 berthing pass) to issue a free **QR Net-Lot ID** tied to polymer type (PA6 vs HDPE) — *no $1,400 buoys needed*.
4. **Circular Recovery-to-Recycling Marketplace ("Wash → Value")**
   - Connects retrieved nets at **Cutbona / Malim / Benaulim** to **cleaning/sorting SHGs** and **recyclers** (modeled on Goa's TREE → Margao → Chennai & Kerala *Suchitwa Sagaram* road-granule chains), estimating **polymer-adjusted payout** (biofouled ₹0–15/kg → washed PA6 ₹90–200/kg) and generating **audit-ready EPR-style recovery certificates** for voluntary CSR sponsors (anticipating India's future fishing-gear EPR mandate).

### Regional Comparison Summary (Why Goa + Malvan Wins)
| Region | Severity | Data Access | Circularity | Goa Hackathon Fit | **Score /20** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Goa** *(primary)* | 4 | 4 | 4 | **5** | **17/20** |
| **Malvan / Sindhudurg (MH)** *(adjacent belt)* | 4 | 4 | 4 | **5** | **17/20** |
| **Tamil Nadu (Gulf of Mannar / Palk Bay)** *(switchable demo preset!)* | **5** | 4 | **5** | 4 | **18/20** |
| **Coastal Karnataka (Netrani / Kundapura)** | 4 | 3 | **5** | 4 | **16/20** |
| **Kerala (Kochi / Kollam)** | 4 | 4 | 4 | 3 | **15/20** |
| **Odisha (Gahirmatha / Rushikulya)** & **Gujarat/Mumbai** | 5 / 4 | 4 | 2 / 3 | 3 | **14/20** |

*Pro Move:* Include a **`Region Switcher` dropdown** (`Goa + Malvan` ↔ `Gulf of Mannar, TN`) in your prototype to prove the engine is coastline-agnostic!

---

## 7. Round 1 PPT Blueprint (10 Concise Slides — Mapped to Official Judging Rubric)

| # | Slide Title | Key Content (Sharp, Visual, Evidence-Backed) | Rubric Hit |
| :---: | :--- | :--- | :--- |
| 1 | **Title & Hook** | Project Name + 1-liner: *"Predicting & Closing the Loop on Goa's Ghost Nets."* Team details + Track: **Data Science & Analytics**. | Relevance |
| 2 | **The Problem (Why Goa, Right Now)** | **15.8+ tonnes** recovered (Mar 2024–Dec 2026, >5t remaining) · **205.75 g/m²** beach litter (#1 India, **36.5% gear**) · **1,683** strandings (2021–25) & **167** dolphins/porpoises (2024–25, 61% Velsao–Mobor). Show visual map of Goa hotspots (Cutbona, Malim, Grande Island, Morjim/Agonda). | Relevance & Impact |
| 3 | **Why Current Solutions Fail** | Visual gap chart: **GGGI** (passive, no drift) · **GhostNetZero** (costly sonar) · **Blue Ocean Gear** ($1,400/buoy) · **India EPR Gap** (fishing gear excluded from PWM rules) · **Biofouled Trap** (₹0 unwashed vs ₹90–200/kg washed PA6). | Innovation |
| 4 | **Our Solution — 4-Pillar Loop** | Simple flowchart: `Predict (Physics + SAR)` → `Report (Anon Bayesian Update)` → `Retrieve (Tide-Aware Route)` → `Recycle (SHG Wash → PA6/HDPE + CSR Cert)`. | Innovation & Impact |
| 5 | **How the Probabilistic Engine Works** | Clean equation + architecture diagram: `Open-Meteo` + `IOC marm` + `GFW AIS + SAR` + `GEBCO` + `OBIS` → **NumPy Lagrangian Engine** → **Uncertainty-Aware Priority Hex Map** (explicitly highlights AIS artisanal blind spot!). | Technical Approach |
| 6 | **Goa-First + Policy Hook (GST Tag & GMFRA 2026)** | Show seasonal loss calendar (Jun–Jul ban, May cyclones, Sep–Dec crowding) + **Zero-Hardware QR Tag** piggybacking Goa DoF's 50% Gill Net subsidy GST invoice & GMFRA Aug 2026 jettty-pass rules. | Relevance & Feasibility |
| 7 | **Target Users, Economics & Impact** | 4 personas: **Fishermen** (less lost gear, safe anon reporting, buyback) · **Dive Teams / Coast Guard** (higher kg/dive, tide-safe routes) · **SHGs / Recyclers** (sorted PA6/HDPE supply) · **CSR / Govt** (SDG 14 & EPR-ready audit trail). | Impact |
| 8 | **Tech Stack & Real Open Data** | Compact table showing **verified live APIs** (Open-Meteo, IOC `marm`, GFW v3 + SAR, GEBCO, OBIS v3, Marine Regions) + FastAPI/NumPy + React/MapLibre GL/Deck.gl + cached fallback mode. | Technical Approach |
| 9 | **36-Hour Implementation Plan** | Hour-by-hour Gantt: `H0–6` data ingest/cache · `H6–16` NumPy drift/snag/KDE engine · `H16–24` MapLibre UI + route optimizer + region switcher · `H24–30` anon report Bayesian update + recycling calculator · `H30–36` validation, polish, demo script. | Feasibility |
| 10 | **Scalability, Limitations & Vision** | Honest limitations table (9 km nearshore resolution, proxy loss rates, no live Goa sighting API yet) + **Goa+Malvan → TN/Karnataka/Odisha** pluggable roadmap + partner fit (NIO, ReefWatch, TREE, GWMC). | Feasibility & Impact |

---

## 8. 36-Hour Hackathon Scope Guardrails
- **BUILD (Real & Working):** Cached + live Open-Meteo grid; live IOC `marm` tide check; NumPy Lagrangian simulation with adjustable windage/season sliders; KDE/H3 priority heatmap with uncertainty layer; interactive **retrieval route optimizer** from Cutbona/Malim/Vasco; **Bayesian confidence boost** when user drops an anonymous report pin; **recycling value estimator** (biofouled → washed PA6/HDPE); **Goa+Malvan ↔ Tamil Nadu** region switcher.
- **MOCK / CONCEPT ONLY (Don't waste 15 hours on):** Live WhatsApp Business API webhook (build an interactive in-app WhatsApp simulator!), ML computer-vision sonar/Sentinel-2 training (mention MARIDA/MADOS as Phase 2!), real payment gateway, user auth/RBAC.

---

## 9. Key Primary Sources & References
- **Goa Recovery & Strandings:** *O Heraldo* (Dec 16 & 24, 2026 — 15,818 kg TREE/EGF/ICG); *Times of India* (2021–2025 Goa stranding report & Dec 23, 2026 WII cetacean survey); CMFRI Kaladharan et al. (2017, *JMBAI*, 205.75 g/m² / 36.5% gear); CSIR-NIO Goa (Dr. Mahua Saha microplastics).
- **Gear Loss & Fleet:** Daniel & Thomas (*Ocean Sci. J.*, 2022, 21% ALDFG proxy); ICAR-CIFT (*FAO Circular 1204*, 24.8% gillnet weight loss); Richardson et al. (2019 *Fish & Fisheries*, 2022 *Sci. Advances*); Goa DoF (`fisheries.goa.gov.in`); CMFRI Census 2016 (`eprints.cmfri.org.in/14541/`).
- **Policy & Recycling:** GMFRA 7th (Jan 2023) & 8th (Aug 2026) Amendments; India PWM Rules 2016/2022/2026 & CPCB EPR Portal; Kerala *Suchitwa Sagaram* / Haritha Karma Sena; Envalior *Akulon RePurposed*; ReefWatch India.
- **APIs & Geospatial:** [Open-Meteo Marine](https://open-meteo.com/en/docs/marine-weather-api) · [IOC Sea Level `marm`](https://www.ioc-sealevelmonitoring.org/) · [Global Fishing Watch API v3](https://globalfishingwatch.org/our-apis/) · [Copernicus Marine](https://data.marine.copernicus.eu/) · [GEBCO](https://www.gebco.net/) · [OBIS API v3](https://api.obis.org/) · [Marine Regions WFS](https://www.marineregions.org/).

> *Note: Several news/report citations collected during research resolve via search redirect URLs; if you include clickable footnotes in your PPT, open each source once to copy the canonical article URL (and verify the exact live deadline on `goabuilds.com`).*
