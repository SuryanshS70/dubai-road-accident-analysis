"""Shared pieces of the dashboard: cached data and models, styling, chart helpers."""
import json
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from . import config as C
from . import data, emergency, hotspots, models
from .areas import nearest_area

NAVY = "#14213d"
BLUE = "#257de0"
ORANGE = "#f47230"
GREEN = "#00b894"
GREY = "#9aa5b1"
INK = "#1b2430"
INK2 = "#5b6675"
PROPOSED = "HASC (proposed)"
METHODS = ["Decision Tree", "K-NN", "Naive Bayes", "SVM", PROPOSED]
METRICS = ["Accuracy", "Precision", "Recall", "Specificity", "F1"]
SEQ = [[0, "#fde8dc"], [0.5, "#f47230"], [1, "#8a2a07"]]
BLUES = [[0, "#f2f7fd"], [0.35, "#a9cbf2"], [0.7, "#257de0"], [1, "#0d3f7a"]]
MAP_CENTER = dict(lat=25.15, lon=55.27)

pio.templates["dubai"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, Segoe UI, Helvetica, Arial, sans-serif", color=INK, size=13),
    paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
    colorway=[BLUE, ORANGE, GREEN, "#f2a600", "#6a4ce2"],
    xaxis=dict(gridcolor="#e9edf2", zerolinecolor="#e9edf2", linecolor="#d5dbe3"),
    yaxis=dict(gridcolor="#e9edf2", zerolinecolor="#e9edf2", linecolor="#d5dbe3"),
    margin=dict(l=10, r=10, t=30, b=10), hoverlabel=dict(bgcolor="#0f1b33", bordercolor="#0f1b33",
                    font=dict(family="Inter, Segoe UI, sans-serif", size=13, color="#ffffff")),
    title=dict(font=dict(size=14, color=INK), x=0, xanchor="left"),
    legend=dict(orientation="h", y=1.08, x=0),
))
pio.templates.default = "plotly_white+dubai"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select, label {
  font-family: 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif !important;}
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"] {display: none !important;}
[data-testid="stHeader"] {background: transparent; height: 2.4rem;}
.block-container {padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1380px;}
h1, h2, h3, h4 {letter-spacing: -0.01em;}

/* sidebar */
[data-testid="stSidebar"] {background: #0f1b33; border-right: 1px solid #0b1426;}
[data-testid="stSidebar"] * {color: #dfe6f1 !important;}
[data-testid="stSidebarNav"] a {border-radius: 9px; padding: 4px 10px; margin: 1px 0;}
[data-testid="stSidebarNav"] a:hover {background: rgba(255,255,255,.06);}
[data-testid="stSidebarNav"] a[aria-current="page"] {background: rgba(244,114,48,.18); box-shadow: inset 3px 0 0 #f47230;}
[data-testid="stSidebarNav"] a[aria-current="page"] span {color: #ffffff !important; font-weight: 600;}
.side-label {font-size: .7rem; letter-spacing: .12em; text-transform: uppercase; opacity: .55; margin: 6px 0 4px 2px;}
.side-foot {font-size: .76rem; opacity: .7; line-height: 1.5; border-top: 1px solid rgba(255,255,255,.1); padding-top: 10px;}

/* page header */
.ph {display:flex; justify-content:space-between; align-items:flex-end; gap: 24px; padding: 4px 0 18px 0;
     border-bottom: 1px solid #e3e8ef; margin-bottom: 20px;}
.ph .eyebrow {font-size: .74rem; font-weight: 700; letter-spacing: .14em; color: #f47230; text-transform: uppercase;}
.ph h1 {font-size: 2.05rem; font-weight: 800; color: #0f1b33; margin: 4px 0 6px 0; padding: 0; line-height: 1.15;}
.ph p {color: #5b6675; font-size: 1.0rem; margin: 0; max-width: 860px; line-height: 1.55;}
.ph .step {font-size: .8rem; color: #8a94a3; white-space: nowrap; font-weight: 600;}
.ph .step b {color: #0f1b33; font-size: 1.5rem; font-weight: 800;}

/* hero on overview */
.hero {position: relative; overflow: hidden; background: radial-gradient(1200px 400px at 85% -20%, #2a6fd6 0%, rgba(42,111,214,0) 60%),
       linear-gradient(120deg, #0f1b33 0%, #16305e 70%); color: white; padding: 40px 44px; border-radius: 20px; margin-bottom: 22px;}
.hero h1 {color: white; font-size: 2.5rem; font-weight: 800; margin: 0 0 10px 0; line-height: 1.12; max-width: 900px;}
.hero p {color: #c9d6ea; font-size: 1.1rem; margin: 0; max-width: 860px; line-height: 1.6;}
.hero .tag {display:inline-block; background: rgba(244,114,48,.2); color: #ffb98f; padding: 5px 12px; border-radius: 99px;
            font-size: .74rem; font-weight: 700; letter-spacing: .1em; margin-bottom: 16px;}
.hero .meta {margin-top: 22px; display:flex; gap: 26px; color:#9fb3d1; font-size:.88rem;}
.hero .meta b {color: white;}

/* cards */
.kpi {background: white; border: 1px solid #e6ebf1; border-radius: 14px; padding: 16px 18px; min-height: 124px;
      box-shadow: 0 1px 2px rgba(15,27,51,.04), 0 4px 14px rgba(15,27,51,.04);}
.kpi .label {color: #6b7584; font-size: .7rem; text-transform: uppercase; letter-spacing: .07em; font-weight: 700;
             display:flex; align-items:center; gap:7px; white-space: nowrap; overflow: hidden;}
.kpi .label .dot {width:8px; height:8px; border-radius:99px; background:#257de0; display:inline-block;}
.kpi.accent .label .dot {background:#f47230;}
.kpi .value {color: #0f1b33; font-size: 1.85rem; font-weight: 800; margin-top: 6px; letter-spacing: -0.02em;
             white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.kpi .sub {color: #6b7584; font-size: .82rem; margin-top: 2px;}
.kpi.small .value {font-size: 1.35rem; margin-top: 8px;}
.finding {min-height: 168px;}
.section {font-size: 1.12rem; font-weight: 700; color: #0f1b33; margin: 2px 0 2px 0;}
.caption {color: #6b7584; font-size: .9rem; margin-bottom: 6px; line-height: 1.5;}
.card {background: white; border: 1px solid #e6ebf1; border-radius: 14px; padding: 18px 20px; min-height: 200px;
       box-shadow: 0 1px 2px rgba(15,27,51,.04), 0 4px 14px rgba(15,27,51,.04);}
.card h4, .card .ttl {margin: 0 0 6px 0; color: #0f1b33; font-weight: 700; font-size: 1.25rem;}
.card.slim {min-height: 0; padding: 10px 14px; margin-bottom: 8px; display:flex; justify-content:space-between; align-items:center;}
.card.proposed {border: 1.5px solid #f47230; background: linear-gradient(180deg,#fff7f2 0%,#ffffff 60%);}
.finding {background:white; border:1px solid #e6ebf1; border-radius:14px; padding:18px 20px; height:100%;
          box-shadow: 0 1px 2px rgba(15,27,51,.04), 0 4px 14px rgba(15,27,51,.04);}
.finding .n {font-size:2rem; font-weight:800; color:#f47230; letter-spacing:-.02em;}
.finding .t {color:#1b2430; font-size:.95rem; line-height:1.5; margin-top:4px;}
.stepcard {background:white; border:1px solid #e6ebf1; border-radius:14px; padding:20px; height:100%; position:relative;}
.stepcard .num {width:34px; height:34px; border-radius:10px; background:#0f1b33; color:white; font-weight:800;
                display:flex; align-items:center; justify-content:center; margin-bottom:12px;}
.stepcard.hl .num {background:#f47230;}
.stepcard .ttl {margin:0 0 6px 0; color:#0f1b33; font-weight:700; font-size:1.08rem;}
.pill {display:inline-block; white-space:nowrap; padding: 3px 10px; border-radius: 99px; font-size: .74rem; font-weight: 700; letter-spacing:.02em;}
.pill.orange {background:#fde3d4; color:#a83c0a;} .pill.blue {background:#dceafb; color:#174f92;}
.pill.grey {background:#eceff3; color:#4a5563;} .pill.green {background:#d5f5ec; color:#05674f;}
.verdict {border-radius: 16px; padding: 22px 24px; color: white; box-shadow: 0 8px 24px rgba(15,27,51,.12);}
.verdict.serious {background: linear-gradient(120deg, #b93a0a, #f47230);}
.verdict.minor {background: linear-gradient(120deg, #123f78, #257de0);}
.verdict .big {font-size: 1.8rem; font-weight: 800; letter-spacing:-.01em;}
.banner {border-radius:14px; padding:16px 20px; background:#0f1b33; color:#dfe6f1; display:flex; gap:16px; align-items:center;}
.banner b {color:white;}
.notes {background:#fffbea; border:1px solid #f4dd8d; border-radius:12px; padding:12px 16px; margin-bottom:16px; color:#5c4a05;}
.notes .h {font-size:.72rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; margin-bottom:4px;}
.notes ul {margin:0; padding-left: 18px;} .notes li {margin: 2px 0; font-size:.93rem;}

/* bordered containers become white cards */
div[class*="st-key-card_"] {background: white; border-radius: 14px !important; border-color: #e6ebf1 !important;
  box-shadow: 0 1px 2px rgba(15,27,51,.04), 0 4px 14px rgba(15,27,51,.04); padding: 18px 20px !important;}
div[data-testid="stTabs"] button p {font-size: .98rem; font-weight: 600;}
div[data-testid="stDataFrame"] {border-radius: 10px; overflow: hidden;}
</style>
"""

PAGES = ["Overview", "Data explorer", "Hotspot discovery", "How HASC works", "Model comparison",
         "Live triage simulator", "Ambulance planning"]


def setup(title):
    st.session_state["_box_i"] = 0
    st.markdown(CSS, unsafe_allow_html=True)


def box():
    """A white rounded card (bordered container with a styling key)."""
    st.session_state["_box_i"] = st.session_state.get("_box_i", 0) + 1
    return st.container(border=True, key=f"card_{st.session_state['_box_i']}")


def page_header(title, subtitle, tag=None):
    n = PAGES.index(title) + 1 if title in PAGES else None
    step = f'<div class="step">STEP <b>{n:02d}</b> / {len(PAGES):02d}</div>' if n else ""
    st.markdown(f'<div class="ph"><div><div class="eyebrow">{tag or ""}</div><h1>{title}</h1><p>{subtitle}</p></div>'
                f'{step}</div>', unsafe_allow_html=True)


def notes(points):
    """Talking points for the presenter, shown only when 'Presenter notes' is on in the sidebar."""
    if st.session_state.get("presenter_notes"):
        items = "".join(f"<li>{p}</li>" for p in points)
        st.markdown(f'<div class="notes"><div class="h">Presenter notes</div><ul>{items}</ul></div>',
                    unsafe_allow_html=True)


def kpi(col, label, value, sub="", style=""):
    col.markdown(f'<div class="kpi {style}"><div class="label"><span class="dot"></span>{label}</div>'
                 f'<div class="value">{value}</div><div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def chart(fig, is_map=False):
    """Show a Plotly figure with our own style: white background, dark tooltips, no toolbar."""
    fig.update_layout(paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      hoverlabel=dict(bgcolor="#0f1b33", bordercolor="#0f1b33",
                                      font=dict(color="#ffffff", size=13, family="Inter, Segoe UI, sans-serif")))
    cfg = {"displayModeBar": False, "displaylogo": False, "scrollZoom": is_map}
    st.plotly_chart(fig, width="stretch", theme=None, config=cfg)


def section(title, caption=None):
    st.markdown(f'<div class="section">{title}</div>', unsafe_allow_html=True)
    if caption:
        st.markdown(f'<div class="caption">{caption}</div>', unsafe_allow_html=True)


def card(title=None, caption=None):
    c = box()
    if title:
        with c:
            section(title, caption)
    return c


# ---------------- cached data ----------------

@st.cache_resource(show_spinner="Loading 427,906 collisions...")
def load_data():
    df = data.load()
    train, test = data.split(df)
    return df, train, test


@st.cache_data(show_spinner=False)
def load_results():
    R = C.RESULTS_DIR
    out = {
        "E1": pd.read_csv(R / "E1_main_comparison.csv", index_col=0),
        "E2": pd.read_csv(R / "E2_imbalance.csv", index_col=0),
        "E3": pd.read_csv(R / "E3_ablation.csv", index_col=0),
        "E4": pd.read_csv(R / "E4_dbscan_sensitivity.csv", index_col=0),
        "E5": pd.read_csv(R / "E5_by_year_tidy.csv"),
        "importance": pd.read_csv(R / "hasc_feature_importance.csv", index_col=0)["importance"],
        "threshold_curve": pd.read_csv(R / "hasc_threshold_curve.csv"),
        "settings": json.loads((R / "model_settings.json").read_text()),
    }
    return out


@st.cache_resource(show_spinner=False)
def fitted_hotspots():
    _, train, _ = load_data()
    return hotspots.Hotspots().fit(train)


@st.cache_data(show_spinner=False)
def dbscan_live(eps, min_samples, y0, y1):
    """Re-run DBSCAN for the slider settings on the chosen years."""
    df, _, _ = load_data()
    sub = df[df.year.between(y0, y1)]
    h = hotspots.Hotspots(eps, min_samples).fit(sub)
    lab = h.assign(sub)
    summ = h.summary(sample=8000)
    d = sub.assign(h=lab)
    hs = d[d.h >= 0].groupby("h").agg(collisions=("h", "size"), serious_rate=("is_serious", "mean"),
                                      serious=("is_serious", "sum"), lat=("lat", "mean"), lon=("lon", "mean"),
                                      peak_hour=("hour", lambda s: s.mode().iloc[0]),
                                      main_type=("collision_type", lambda s: s.mode().iloc[0]))
    hs["score"] = hs.collisions + 2 * hs.serious
    hs["area"] = nearest_area(hs.lat.to_numpy(), hs.lon.to_numpy())
    hs = hs.sort_values("score", ascending=False).reset_index(drop=True)
    hs.index = hs.index + 1
    bg = d.sample(min(45_000, len(d)), random_state=1)[["lat", "lon", "h"]]
    return summ, hs, bg


@st.cache_resource(show_spinner=False)
def live_models():
    """Train HASC and the four class methods once, for the live triage simulator."""
    _, train, _ = load_data()
    res = load_results()
    hot = fitted_hotspots()
    y = train.is_serious.to_numpy()
    Xb = data.base_features(train, train)
    Htr, _ = hotspots.hotspot_features(hot, train, train, is_train=True)
    Xh = pd.concat([Xb, Htr], axis=1)
    hasc = models.HASC()
    hasc.threshold_ = res["settings"][PROPOSED]["threshold"]
    hasc.fit(Xh, y)
    base = {}
    for name, (model, _) in models.make_baselines().items():
        p = res["settings"][name]["params"]
        if name == "Naive Bayes":
            Xc = data.categorical_features(train, train)
            model.set_params(min_categories=(Xc.max() + 2).to_numpy(), **p)
            model.fit(Xc, y)
        else:
            model.set_params(**p)
            idx = models.balanced_sample(y, C.KNN_TRAIN_SAMPLE) if name == "K-NN" else np.arange(len(y))
            model.fit(Xb.iloc[idx], y[idx])
        base[name] = model
    return {"hasc": hasc, "hasc_cols": list(Xh.columns), "base": base, "hot": hot}


@st.cache_data(show_spinner=False)
def standby(k, y0, y1):
    df, _, _ = load_data()
    sub = df[df.year.between(y0, y1)].reset_index(drop=True)
    pts = emergency.standby_points(sub, k=k)
    pts["area"] = nearest_area(pts.lat.to_numpy(), pts.lon.to_numpy())
    s = sub[sub.is_serious == 1]
    from sklearn.neighbors import NearestNeighbors
    lat0, lon0 = 25.0, 55.2
    px = (pts.lon - lon0) * 111_320 * np.cos(np.radians(lat0))
    py = (pts.lat - lat0) * 110_574
    d, _ = NearestNeighbors(n_neighbors=1).fit(np.c_[px, py]).kneighbors(s[["x_m", "y_m"]].to_numpy())
    return pts, d[:, 0] / 1000, s[["lat", "lon"]]


# ---------------- one collision -> feature row ----------------

def record(collision_type, when: datetime, lat, lon):
    lat0, lon0 = 25.0, 55.2
    x = (lon - lon0) * 111_320 * np.cos(np.radians(lat0))
    y = (lat - lat0) * 110_574
    dow = when.weekday()
    weekend = dow in (5, 6) if when >= datetime(2022, 1, 1) else dow in (4, 5)
    return pd.DataFrame([{
        "collision_type": collision_type, "hour": when.hour, "month": when.month, "dow": dow,
        "day_of_week": when.strftime("%A"), "is_weekend": weekend, "is_rush_hour": when.hour in (7, 8, 17, 18, 19),
        "season": "Summer" if when.month in (5, 6, 7, 8, 9) else "Winter",
        "covid_period": datetime(2020, 3, 15) <= when <= datetime(2021, 6, 30),
        "in_hatta": 24.70 <= lat <= 24.90 and 55.95 <= lon <= 56.25,
        "x_m": x, "y_m": y, "lat": lat, "lon": lon,
        "grid_500m": f"{int(x // 500)}_{int(y // 500)}", "year": when.year, "is_serious": 0,
    }])


def map_style():
    return "carto-positron" if st.session_state.get("basemap", "Street map") == "Street map" else "white-bg"


FEATURE_NAMES = {
    "hotspot_type_serious_rate": "Type risk at hotspot", "grid_serious_rate": "Risk in 500 m cell",
    "dist_hotspot_km": "Distance to hotspot", "hotspot_serious_rate": "Hotspot risk", "hotspot_size": "Hotspot size",
    "in_hotspot": "In a hotspot", "grid_density": "Collision density", "hour_cos": "Hour (cos)", "hour_sin": "Hour (sin)",
    "month_sin": "Month (sin)", "month_cos": "Month (cos)", "dow": "Day of week", "is_weekend": "Weekend",
    "is_rush_hour": "Rush hour", "is_summer": "Summer", "covid_period": "COVID period", "in_hatta": "Hatta",
}


def feature_name(f):
    return FEATURE_NAMES.get(f, f.replace("type=", "Type: ").replace(" collision", ""))


def short(t):
    return t.split(" (")[0]


def hero_note(text):
    st.markdown(f'<div class="caption">{text}</div>', unsafe_allow_html=True)
