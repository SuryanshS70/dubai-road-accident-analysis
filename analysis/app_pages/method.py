import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import dash as D

D.setup("How HASC works")
D.page_header("How HASC works",
              "HASC, the Hotspot-Aware Severity Classifier, is our proposed method. It adds what the city's history "
              "says about a place to what is known about the collision itself.", tag="Proposed method")
D.notes([
    "The four class methods see each collision in isolation: type, time, day.",
    "HASC adds <b>spatial memory</b>: how often this kind of collision has been serious at this exact hotspot.",
    "The chart in the middle is the key argument: the same collision type is far more dangerous in some hotspots than others.",
])

steps = [
    ("1", "Find hotspots", "DBSCAN on collision coordinates (eps 200 m, min_samples 150), training years only.", ""),
    ("2", "Describe each place", "Six hotspot features: inside a hotspot, its size, distance to the nearest hotspot, "
                                 "and its historical serious rates.", "hl"),
    ("3", "Learn with care for imbalance", "40 bagged decision trees with class weights for the 13% Serious class "
                                            "(ensemble + class imbalance lectures).", ""),
    ("4", "Pick the decision threshold", "Tuned for F1 on 2024, a year held out from training, then the model is "
                                          "refit on 2018–2024.", ""),
]
cols = st.columns(4)
for col, (n, h, t, cls) in zip(cols, steps):
    col.markdown(f'<div class="stepcard {cls}"><div class="num">{n}</div><div class="ttl">{h}</div><div class="caption">{t}</div></div>',
                 unsafe_allow_html=True)
st.write("")

df, train, _ = D.load_data()
hot = D.fitted_hotspots()


@st.cache_data(show_spinner=False)
def rates_by_hotspot():
    lab = hot.assign(train)
    d = train.assign(h=lab)
    d = d[d.h >= 0]
    g = d.groupby(["collision_type", "h"]).is_serious.agg(["mean", "size"]).reset_index()
    return g[g["size"] >= 40]


g = rates_by_hotspot()
types = ["Pedestrian run-over", "Two-wheeler (motorcycle/bicycle)", "Rollover", "Vehicle-vehicle collision",
         "Hit and run", "Fixed-object collision"]
left, right = st.columns([1.4, 1])
with left, D.card("Why location matters",
                  "Serious share of the same collision type in different hotspots (each dot = one hotspot with 40+ such collisions). "
                  "The diamond is the Dubai-wide average."):
    fig = go.Figure()
    rng = np.random.default_rng(0)
    for i, t in enumerate(types):
        s = g[g.collision_type == t]
        fig.add_trace(go.Scatter(x=s["mean"] * 100, y=i + rng.uniform(-0.18, 0.18, len(s)), mode="markers",
                                 marker=dict(size=7, color=D.ORANGE, opacity=0.55, line=dict(width=0.5, color="white")),
                                 customdata=s["size"], showlegend=False,
                                 hovertemplate=f"<b>{D.short(t)}</b><br>" + "%{x:.0f}% serious in this hotspot"
                                               "<br>%{customdata} collisions<extra></extra>"))
        avg = train[train.collision_type == t].is_serious.mean() * 100
        fig.add_trace(go.Scatter(x=[avg], y=[i], mode="markers", marker=dict(symbol="diamond", size=14, color=D.NAVY,
                                 line=dict(color="white", width=1.5)), showlegend=False,
                                 hovertemplate=f"Dubai average: {avg:.0f}%<extra></extra>"))
    fig.update_layout(height=430, xaxis_title="% serious", yaxis=dict(tickvals=list(range(len(types))),
                      ticktext=[D.short(t) for t in types], showgrid=False, autorange="reversed"), margin=dict(t=10))
    D.chart(fig)
with right, D.card("The six hotspot features", "All computed from training data only"):
    st.markdown("""
| Feature | Meaning |
|---|---|
| `in_hotspot` | inside a DBSCAN hotspot or not |
| `hotspot_size` | collisions per year in that hotspot |
| `dist_hotspot_km` | distance to the nearest hotspot centre |
| `hotspot_serious_rate` | past serious share in that hotspot |
| `hotspot_type_serious_rate` | past serious share **for this collision type** in that hotspot |
| `grid_serious_rate` | past serious share in the 500 m grid cell |
""")
    st.caption("Serious rates are smoothed and computed out-of-fold on the training set, so no collision ever sees its "
               "own label (no target leakage).")

res = D.load_results()
a, b, c = st.columns(3)
with a, D.card("Most important features", "Orange = hotspot features"):
    imp = res["importance"].head(8)[::-1]
    hotf = {"in_hotspot", "hotspot_size", "dist_hotspot_km", "hotspot_serious_rate", "hotspot_type_serious_rate",
            "grid_serious_rate"}
    fig = go.Figure(go.Bar(x=imp.values, y=[D.feature_name(i) for i in imp.index], orientation="h",
                           marker_color=[D.ORANGE if i in hotf else D.GREY for i in imp.index]))
    fig.update_layout(height=300, xaxis=dict(title="importance", nticks=4), yaxis=dict(showgrid=False), margin=dict(t=10))
    D.chart(fig)
with b, D.card("Threshold tuning", "F1 on the 2024 validation year"):
    d = res["threshold_curve"]
    thr = res["settings"][D.PROPOSED]["threshold"]
    fig = go.Figure(go.Scatter(x=d.threshold, y=d.F1, mode="lines", line=dict(color=D.BLUE, width=3),
                               hovertemplate="threshold %{x:.2f}: F1 %{y:.3f}<extra></extra>"))
    fig.add_vline(x=thr, line_dash="dash", line_color=D.ORANGE)
    fig.add_annotation(x=thr, y=d.F1.min(), text=f"chosen {thr:.2f}", showarrow=False, xanchor="right", xshift=-6,
                       yanchor="bottom", font=dict(color=D.ORANGE, size=12), bgcolor="white")
    fig.update_layout(height=300, xaxis_title="decision threshold", yaxis_title="F1", margin=dict(t=10))
    D.chart(fig)
with c, D.card("Ablation", "Same model with and without the hotspot features"):
    e3 = res["E3"]
    fig = go.Figure()
    for n, colr, lab in zip(e3.index, [D.GREY, D.ORANGE], ["Without", "With hotspot features"]):
        fig.add_bar(name=lab, x=["Recall", "Specificity", "F1"], y=e3.loc[n, ["Recall", "Specificity", "F1"]],
                    marker_color=colr, text=[f"{v:.2f}" for v in e3.loc[n, ["Recall", "Specificity", "F1"]]],
                    textposition="outside", cliponaxis=False)
    fig.update_layout(barmode="group", height=300, yaxis_range=[0, 1.05], margin=dict(t=40),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, bgcolor="rgba(0,0,0,0)"))
    D.chart(fig)
r0, r1 = e3.iloc[0].Recall, e3.iloc[1].Recall
st.success(f"**The hotspot features catch about {(r1 - r0) * 100:.0f} more serious collisions out of every 100** "
           f"(Recall {r0:.2f} → {r1:.2f}) at the same F1.", icon=":material/insights:")
