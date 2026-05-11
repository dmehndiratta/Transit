# Application Notes — Transit BI Analyst Role

Running list of decisions, methods, and observations from the REM × BIXI
project that map to specific bullets in the Transit BI Analyst job posting.
Companion to the dashboard and the short report.

## Headline findings

| Event              | Unmatched     | Matched (K=5)       | Sample (treated/control) |
|--------------------|---------------|---------------------|--------------------------|
| South Shore (2023) | +6.1%, p=0.45 | **+10.4%, p=0.22**  | 15 / 871 → 15 / 66       |
| Deux-Montagnes (2025)| +11.6%, p=0.077 | **+2.7%, p=0.73** | 37 / 1152 → 37 / 166     |

Neither matched estimate rejects the null at conventional levels.
Substantively: the data is consistent with a small positive effect of REM
proximity on BIXI demand, but this study lacks the statistical power to
confirm it.

## Pipeline & data engineering

- **Built a chunked data pipeline to handle ~13 GB of raw open data**
  across 5 years of BIXI trip records (2022–2026). Each annual file is
  2.5+ GB so the pipeline reads in chunks,
  aggregates to station-week trip counts on the fly, and discards raw
  chunks. The full dataset compresses to ~124K panel rows that fit
  comfortably in memory and load in seconds for downstream analysis.
  *Maps to:* "build robust, scalable analytical pipelines."

- **Worked with raw production-format data** (Unix millisecond timestamps,
  embedded station metadata, missing values from real-world edge cases
  like in-progress trips), not pre-cleaned Kaggle datasets.
  *Maps to:* familiarity with messy real-world data, ETL judgment.

- **Spotted and fixed a station-renaming issue in BIXI's data.** As the
  REM opened nearby, BIXI renamed several stations (e.g. "de la
  Gauchetière / Mansfield" → "Gare Centrale (...)" → "REM Gare Centrale
  (...)"). Naive grouping by name would have treated one physical station
  as three separate stations across years and destroyed the DiD
  identification. Deduplicated by rounded coordinates (~11m precision)
  to map name variants to a single canonical station_id, then
  re-aggregated the panel.
  *Maps to:* "translate data speak to human speak," real-world data
  judgment, methodological care.

- **Built on open data only** fully reproducible, no privileged access.
  Anyone can clone the repo, follow the README, and rerun the entire
  analysis.
  *Maps to:* reproducibility, transparency.

## Methodology

- **Excluded 2021 BIXI data from the analysis window** to avoid
  contaminating the pre-treatment trend with residual COVID effects
  (work-from-home, lockdown recovery dynamics). The South Shore REM
  opened in July 2023, leaving an 18-month "clean" pre-period (Jan 2022 –
  June 2023) which is well within the standard for DiD parallel trends
  tests.
  *Maps to:* statistical judgment, knowing when data needs to be excluded
  for valid identification.

- **Chose difference-in-differences over correlation** to identify
  causal impact, not just association. Two-way fixed effects with
  cluster-robust standard errors.
  *Maps to:* "hypothesis testing," "statistical significance."

- **Tested parallel trends explicitly** via event-study leads and lags
  plus a placebo test in a pre-treatment month, rather than asserting
  the assumption.
  *Maps to:* statistical rigor.

- **Defined treatment using a 500m walking-distance buffer** around new
  REM stations — the standard transit accessibility threshold in urban
  planning literature, equivalent to a ~6-minute walk. Sensitivity tests
  at 300m and 800m planned as future robustness work.
  *Maps to:* domain-aware methodology choice.

- **Two natural experiments embedded in one panel** — South Shore opening
  (July 2023) and Deux-Montagnes opening (Nov 2025). Same dataset enables
  two independent DiD estimates plus an eventual stacked event study.
  *Maps to:* multiple-event causal design.

- **Honest event-study findings:** for South Shore, parallel trends held
  cleanly in the immediate pre-event period (months -4 to -1) but
  pre-event coefficients in summer 2022 (months -11 to -9) were positive
  and significant, indicating partial parallel-trends violation. For
  Deux-Montagnes (matched panel), parallel trends held cleanly across
  the full pre-event window. Reported both transparently rather than
  picking specifications that hide it.
  *Maps to:* "knowing when a number doesn't mean what it looks like,"
  statistical integrity.

- **Implemented nearest-neighbor matching** (K=5) on standardized
  log(pre-period trips) + latitude + longitude to construct comparable
  control pools. Matching reduces the control pool from ~1,150
  heterogeneous stations to ~70–180 stations that resemble treated
  stations on baseline activity and geography.
  *Maps to:* "calculate sample sizes for statistical significance,"
  "convenience samples" awareness, methodological rigor.

- **Reported precision-limited null results faithfully.** Did not (a)
  fish for a smaller p-value with arbitrary specification changes,
  (b) expand the treatment radius until significance appeared, or
  (c) bury the result. The interesting finding is the *pattern across
  events*, not the magnitude of any single coefficient.
  *Maps to:* statistical integrity, "calculate the required sample size
  for statistical significance."

- **Matching cut in opposite directions across the two events** —
  *inflating* the SS estimate (heterogeneous controls were diluting a
  possible real effect, +6.1% → +10.4%) and *deflating* the DM estimate
  (heterogeneous controls were inflating an apparent effect via
  comparison bias, +11.6% → +2.7%).
  *Maps to:* statistical integrity, knowing when matching helps and how
  to interpret what it reveals.


## Dashboard & communication

- **Built an interactive Streamlit dashboard** that surfaces the analysis
  for a non-technical reader: Montreal map with treated/control BIXI
  stations + REM stations, time-series of weekly trips with event
  markers, headline DiD estimates with 95% confidence intervals
  side-by-side, and a methodology section that explains identification
  in plain English.
  *Maps to:* "craft compelling dashboards, maps, and custom reports."

- **Designed visualizations to be honest about uncertainty.** Every
  estimate displayed with confidence intervals; sample sizes shown
  prominently; methodology limitations called out in the dashboard
  itself, not buried in a footnote.
  *Maps to:* honest analyst communication, "knowing when a number
  doesn't mean what it looks like."

## What I'd add given more time

1. **Stacked event study** combining both events for joint statistical
   power. With 52 treated stations across two events, the combined
   estimate would have markedly tighter confidence intervals.
2. **ML counterfactual** gradient-boosted trees trained on pre-event
   data to predict post-event ridership at treated stations as an
   independent robustness check on the regression specification.
3. **Re-run after the Anse-à-l'Orme branch opens** (May 18, 2026) for a
   third natural experiment with a fresh cluster of West Island BIXI
   stations.
4. **Pair with GTFS schedule and realtime feeds** to extend the analysis
   to prediction accuracy and service reliability.
5. **Layer in STM bus + Metro ridership data** (where available via
   partnership) for a complete multimodal picture of how new rail
   capacity reallocates trips across the network.
