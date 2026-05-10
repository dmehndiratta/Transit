# How Did Montreal's New Light Rail Affect BIXI Bike-Share Demand?

**A causal analysis of two REM openings using ~48.5M anonymized BIXI trip records**

*Dhruv Mehndiratta · May 2026 · [Live dashboard]() · [Code](https://github.com/)*

---

## TL;DR

The REM (Réseau express métropolitain) opened two new branches in recent years — the South Shore branch in July 2023 and the Deux-Montagnes branch in November 2025. Did either one shift demand at nearby BIXI stations?

After matching treated BIXI stations to comparable controls, **neither event produced a statistically significant change in ridership**. Point estimates are positive (+2.7% and +10.4%) but confidence intervals span zero in both cases. The data is consistent with a small positive complementarity effect (riders using BIXI for first/last-mile connections to REM), but this study lacks the power to confirm it.

## Findings

| Event | Treated stations | Effect estimate | 95% CI | p-value |
|---|---|---|---|---|
| South Shore (Jul 2023) | 15 | **+10.4%** | [-5.7%, +29.2%] | 0.22 |
| Deux-Montagnes (Nov 2025) | 37 | **+2.7%** | [-11.5%, +19.1%] | 0.73 |

*Effect = percent change in weekly BIXI trips at stations within 500m of new REM stations vs. matched controls. Estimates from two-way fixed effects difference-in-differences with station-clustered standard errors.*

## Why matched estimates matter

A naive analysis using all available control stations would have shown the Deux-Montagnes opening producing a +11.6% effect approaching conventional significance (p=0.077). Applying nearest-neighbor matching on pre-period activity and geography revealed that **roughly 80% of that apparent effect was bias** from comparing treated downtown stations against dissimilar far-flung controls.

Matching cut the opposite direction for South Shore — heterogeneous controls were *diluting* a possible real effect, which grew after matching to a comparable control pool.

The lesson is straightforward: a positive number found by comparing apples to oranges is not a finding. Matching forces an apples-to-apples comparison and reveals what the data actually supports.

## Caveats

- **Small treated samples** for both events (15 and 37 stations) limit statistical power. The South Shore branch has only one downtown station inside BIXI's 2023 footprint.
- **Short post-event window for Deux-Montagnes** (~6 months as of analysis date) makes gradually-emerging effects hard to detect.
- **Some pre-trend heterogeneity** in the South Shore event study (summer 2022 coefficients were non-zero), suggesting matching only partially balanced the comparison. The Deux-Montagnes matched event study showed clean parallel trends.
- **Local validity**: estimates apply to BIXI's service area, not to neighborhoods outside it.

## What I'd do next

1. **Stack both events into a joint event study** to roughly double effective sample size and tighten CIs.
2. **Add an ML counterfactual** (gradient-boosted trees trained on pre-event data) as an independent robustness check on the regression specification.
3. **Re-run after the Anse-à-l'Orme branch opens** (May 18, 2026) for a third natural experiment with a fresh treated cluster of West Island stations.
4. **Extend to other modes** — pair with STM bus and Metro ridership where available — for a complete picture of how new rail capacity reallocates trips across the multimodal network.

## Methodology in brief

Two-way fixed effects difference-in-differences:

> log(trips<sub>it</sub> + 1) = α<sub>i</sub> + λ<sub>t</sub> + β · (treated<sub>i</sub> × post<sub>t</sub>) + ε<sub>it</sub>

Station fixed effects α<sub>i</sub> absorb time-invariant differences between stations. Week fixed effects λ<sub>t</sub> absorb common shocks (weather, holidays, season, gas prices). Standard errors clustered at the station level. Treatment defined as BIXI stations within 500m of a new REM station — the standard transit accessibility threshold (~6-minute walk).

Nearest-neighbor matching uses k=5 controls per treated station, matched on standardized log(pre-period mean trips) + latitude + longitude. Built in Python with pandas, linearmodels, and scikit-learn.

Pipeline: ~13 GB of raw BIXI trip CSVs aggregated via chunked Pandas to a station-week panel of ~124K rows. Stations deduplicated by coordinates because BIXI renamed several over time as the REM opened (e.g. *de la Gauchetière / Mansfield* → *Gare Centrale* → *REM Gare Centrale*) — naive grouping by name would have treated single physical stations as multiple entities and broken the DiD identification.

Full reproducible code at [GitHub repo URL].
