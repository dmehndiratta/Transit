"""
REM × BIXI dashboard
Causal analysis of how new REM light-rail stations affected
BIXI bike-share demand in Montreal.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# Page config & data loading
# ============================================================
st.set_page_config(
    page_title="REM × BIXI Causal Analysis",
    page_icon="🚲",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DATA_DIR = Path("data_processed")

@st.cache_data
def load_results():
    with open(DATA_DIR / "regression_results.json") as f:
        return json.load(f)

@st.cache_data
def load_stations():
    return pd.read_csv(DATA_DIR / "stations_with_treatment.csv")

@st.cache_data
def load_rem():
    return pd.read_csv(DATA_DIR / "rem_stations.csv", parse_dates=["open_date"])

@st.cache_data
def load_panel(name):
    return pd.read_csv(DATA_DIR / f"{name}_matched_panel.csv", parse_dates=["year_week"])

results = load_results()
stations = load_stations()
rem = load_rem()
ss_panel_d = load_panel("ss")
dm_panel_d = load_panel("dm")

ss = results["south_shore"]
dm = results["deux_montagnes"]

EVENT_SS = pd.Timestamp("2023-07-31")
EVENT_DM = pd.Timestamp("2025-11-17")

# ============================================================
# Header
# ============================================================
st.title("Did the REM reshape Montreal's bike-share demand?")
st.markdown(
    "*A causal analysis of how new REM light-rail stations affected BIXI usage "
    "at nearby bike-share stations. Built with BIXI open data (~48.5M trips, 2022–2026), "
    "difference-in-differences identification, and nearest-neighbor matching.*"
)
st.markdown("**Dhruv Mehndiratta** · [GitHub](https://github.com/) · *Built as part of an application for Transit's Business Intelligence Analyst role*")

st.divider()

# ============================================================
# KPI row
# ============================================================
c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "South Shore REM (Jul 2023)",
    f"{ss['matched']['pct_effect']:+.1f}%",
    f"95% CI: [{ss['matched']['pct_ci_low']:+.1f}%, {ss['matched']['pct_ci_high']:+.1f}%]",
    delta_color="off",
)
c2.metric(
    "Deux-Montagnes REM (Nov 2025)",
    f"{dm['matched']['pct_effect']:+.1f}%",
    f"95% CI: [{dm['matched']['pct_ci_low']:+.1f}%, {dm['matched']['pct_ci_high']:+.1f}%]",
    delta_color="off",
)
c3.metric("Treated stations", f"{ss['treated_n'] + dm['treated_n']}")
c4.metric("BIXI trips analyzed", "48.5M")

st.info(
    "**Headline finding:** Across two natural experiments, point estimates suggest a small "
    "positive effect of REM proximity on BIXI demand (+2.7% to +10.4% after matching), "
    "but neither effect rejects the null at conventional significance levels. The matched "
    "estimates above use nearest-neighbor matching on pre-period activity and geography "
    "to construct credible control groups — and reveal that for Deux-Montagnes, ~80% of "
    "the apparent unmatched effect was bias from heterogeneous controls."
)

st.divider()

# ============================================================
# Tabs
# ============================================================
tab_map, tab_ts, tab_did, tab_meth = st.tabs(
    ["📍 Map", "📈 Time series", "📊 DiD results", "📝 Methodology"]
)

# --- Map tab ------------------------------------------------
with tab_map:
    st.subheader("BIXI station treatment status")
    st.caption(
        "Each dot is a BIXI station; color indicates whether it falls within 500m "
        "of a new REM station. REM stations themselves are shown as larger black markers."
    )

    sp = stations.dropna(subset=["lat", "lon"]).copy()
    label_map = {
        "control": "Control",
        "south_shore": "Treated — South Shore",
        "deux_montagnes": "Treated — Deux-Montagnes",
        "both": "Treated — both events",
    }
    sp["legend"] = sp["treatment"].map(label_map)

    fig_map = px.scatter_mapbox(
        sp,
        lat="lat", lon="lon",
        color="legend",
        color_discrete_map={
            "Control": "#cccccc",
            "Treated — South Shore": "#d62728",
            "Treated — Deux-Montagnes": "#2ca02c",
            "Treated — both events": "#9467bd",
        },
        hover_data={"station_name": True, "arrondissement": True, "lat": False, "lon": False, "legend": False},
        zoom=10.5,
        height=620,
        opacity=0.7,
        center={"lat": 45.52, "lon": -73.65},
    )

    # REM stations as larger black markers
    fig_map.add_trace(go.Scattermapbox(
        lat=rem["lat"], lon=rem["lon"],
        mode="markers",
        marker=dict(size=14, color="black"),
        name="REM stations",
        text=rem["station"] + " (" + rem["branch"] + ")",
        hoverinfo="text",
    ))

    fig_map.update_layout(
        mapbox_style="open-street-map",
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01,
                    bgcolor="rgba(255,255,255,0.85)"),
    )
    st.plotly_chart(fig_map, use_container_width=True)

# --- Time series tab ----------------------------------------
with tab_ts:
    st.subheader("Weekly BIXI trip volumes — treated vs matched controls")

    event_choice = st.radio(
        "Event:", ["South Shore (Jul 2023)", "Deux-Montagnes (Nov 2025)"],
        horizontal=True,
    )
    if event_choice.startswith("South"):
        df = ss_panel_d
        event_date = EVENT_SS
        treated_name = "south_shore"
    else:
        df = dm_panel_d
        event_date = EVENT_DM
        treated_name = "deux_montagnes"

    df_ts = df.copy()
    df_ts["treated"] = (df_ts["treatment"] == treated_name).astype(int)
    trends = df_ts.groupby(["year_week", "treated"])["trips"].mean().reset_index()
    trends["group"] = trends["treated"].map({1: "Treated", 0: "Matched controls"})

    fig_ts = px.line(
        trends, x="year_week", y="trips", color="group",
        color_discrete_map={"Treated": "#d62728", "Matched controls": "#1f77b4"},
        labels={"year_week": "Week", "trips": "Mean trips per station per week"},
        height=480,
    )
    # Use explicit shape + annotation instead of add_vline 
    # (pandas 3.x + plotly compatibility issue with timestamp annotations)
    fig_ts.add_shape(
        type="line",
        x0=event_date, x1=event_date,
        y0=0, y1=1, yref="paper",
        line=dict(color="black", dash="dash", width=1.5),
    )
    fig_ts.add_annotation(
        x=event_date, y=1.02, yref="paper",
        text="REM opens", showarrow=False,
        xanchor="left", font=dict(size=11),
    )
    fig_ts.update_layout(legend_title_text="")
    st.plotly_chart(fig_ts, use_container_width=True)

    st.caption(
        "If parallel trends hold, the lines should track each other before the event. "
        "Post-event divergence (treated rises faster than matched controls) would indicate "
        "a positive REM → BIXI effect; the opposite would indicate cannibalization."
    )

# --- DiD results tab ----------------------------------------
with tab_did:
    st.subheader("Difference-in-differences estimates")

    rows = [
        ("South Shore (2023)", "Unmatched",
         ss["treated_n"], ss["control_n_unmatched"],
         ss["unmatched"]["pct_effect"], ss["unmatched"]["pct_ci_low"], ss["unmatched"]["pct_ci_high"], ss["unmatched"]["pval"]),
        ("South Shore (2023)", "Matched (k=5)",
         ss["treated_n"], ss["control_n_matched"],
         ss["matched"]["pct_effect"], ss["matched"]["pct_ci_low"], ss["matched"]["pct_ci_high"], ss["matched"]["pval"]),
        ("Deux-Montagnes (2025)", "Unmatched",
         dm["treated_n"], dm["control_n_unmatched"],
         dm["unmatched"]["pct_effect"], dm["unmatched"]["pct_ci_low"], dm["unmatched"]["pct_ci_high"], dm["unmatched"]["pval"]),
        ("Deux-Montagnes (2025)", "Matched (k=5)",
         dm["treated_n"], dm["control_n_matched"],
         dm["matched"]["pct_effect"], dm["matched"]["pct_ci_low"], dm["matched"]["pct_ci_high"], dm["matched"]["pval"]),
    ]
    df_table = pd.DataFrame(rows, columns=["Event", "Specification", "Treated N", "Control N", "Effect (%)", "CI low", "CI high", "p-value"])
    df_table["95% CI"] = df_table.apply(lambda r: f"[{r['CI low']:+.1f}%, {r['CI high']:+.1f}%]", axis=1)
    df_table["Effect (%)"] = df_table["Effect (%)"].apply(lambda x: f"{x:+.1f}%")
    df_table["p-value"] = df_table["p-value"].apply(lambda x: f"{x:.3f}")
    df_show = df_table[["Event", "Specification", "Treated N", "Control N", "Effect (%)", "95% CI", "p-value"]]
    st.dataframe(df_show, use_container_width=True, hide_index=True)

    st.markdown("##### Coefficient comparison")
    fig_coef = go.Figure()
    for i, row in enumerate(rows):
        event, spec, tn, cn, eff, lo, hi, pv = row
        label = f"{event} — {spec}"
        fig_coef.add_trace(go.Scatter(
            x=[eff], y=[label],
            error_x=dict(type="data", symmetric=False, array=[hi - eff], arrayminus=[eff - lo]),
            mode="markers", marker=dict(size=12),
            name=label, showlegend=False,
        ))
    fig_coef.add_vline(x=0, line_dash="dash", line_color="gray")
    fig_coef.update_layout(
        xaxis_title="Effect on BIXI trips (%)",
        height=350,
        margin=dict(l=200),
    )
    st.plotly_chart(fig_coef, use_container_width=True)

    st.markdown("##### Event studies — parallel-trends test")
    cl, cr = st.columns(2)
    with cl:
        st.image(str(DATA_DIR / "event_study_south_shore.png"),
                 caption="South Shore (unmatched panel — pre-event coefficients in summer 2022 are non-zero, partial parallel-trends violation)")
    with cr:
        st.image(str(DATA_DIR / "event_study_deux_montagnes.png"),
                 caption="Deux-Montagnes (matched panel — pre-event coefficients all near zero, parallel trends formally validated)")

# --- Methodology tab ----------------------------------------
with tab_meth:
    st.markdown(r"""
### Research question
Did the REM (Réseau express métropolitain) South Shore opening (July 31, 2023) and Deux-Montagnes opening (Nov 17, 2025) cause changes in BIXI bike-share demand at stations within walking distance of the new rail stations?

### Data
~48.5M anonymized BIXI trips spanning 2022–2026, downloaded as open data from BIXI Montréal. Aggregated to a station-week panel (~124K rows after deduplication) using a chunked Pandas pipeline — raw data is ~13 GB, too large to load whole. Stations deduplicated by coordinates because BIXI renamed many of them as the REM opened (e.g. *de la Gauchetière / Mansfield* → *Gare Centrale (...)* → *REM Gare Centrale (...)*); naive grouping by name would have treated a single physical station as three across years and broken the DiD.

### Treatment definition
A BIXI station is *treated* if it lies within 500m of a new REM station — the standard transit accessibility threshold (~6-minute walk). 32 stations are within range of South Shore REM stations; 55 of Deux-Montagnes; 8 within range of both.

### Identification
Two-way fixed effects difference-in-differences:

$$\log(trips_{it} + 1) = \alpha_i + \lambda_t + \beta(treated_i \times post_t) + \epsilon_{it}$$

Station fixed effects $\alpha_i$ absorb time-invariant differences. Week fixed effects $\lambda_t$ absorb common shocks (weather, gas prices, holidays, season). Standard errors clustered at the station level.

### Robustness: nearest-neighbor matching
Nearest-neighbor matching with k=5 on standardized log(pre-period trips) + latitude + longitude. The matching procedure cut in *opposite directions* across the two events:

- For **Deux-Montagnes**, matching shrank the unmatched +11.6% (p=0.077) to +2.7% (p=0.73) — ~80% of the apparent effect was bias from heterogeneous controls.
- For **South Shore**, matching grew the unmatched +6.1% (p=0.45) to +10.4% (p=0.22) — heterogeneous controls were diluting a possible real effect.

This pattern is the kind of finding a careful analyst should expect to see and interpret, not run from. Matching isn't about chasing significance; it can cut either direction depending on whether the dilution was bias or noise.

### Caveats
- Small treated samples (15 SS, 37 DM after activity filtering) limit statistical power.
- Deux-Montagnes post-period is short (~6 months as of May 2026).
- The South Shore event-study showed positive pre-event coefficients in summer 2022, suggesting some pre-trend heterogeneity that matching only partially addressed. The Deux-Montagnes matched event study shows clean parallel trends.

### What I'd add given more time
- Stacked event study combining both events for joint statistical power.
- ML counterfactual (gradient-boosted trees trained on pre-period to predict post-period) as an independent second-opinion estimate.
- Re-run after the REM West Island branch opens (May 18, 2026) for a third natural experiment.

---

*Built using BIXI Montréal open data and public REM station information. All analysis code reproducible from the GitHub repo.*
""")