from datetime import date, datetime, time

import folium
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from src import dash as D
from src import data, hotspots
from src.areas import nearest_area

D.setup("Live triage simulator")
D.page_header("Live triage simulator",
              "A new collision has just been reported. Describe it, click where it happened, and see how each model "
              "would prioritise the call.", tag="Try it live")
D.notes([
    "Pick <b>Pedestrian hit in Deira</b>: every model says Serious, HASC with a high score.",
    "Now keep the same place but change the type to <b>Fixed-object collision</b>: the score drops sharply.",
    "Then click a quiet spot outside the hotspots: the 'Why' chart shows the place's history pulling the score.",
])

df, train, _ = D.load_data()
with st.spinner("Preparing the live models (first launch only, about 30–60 seconds)..."):
    M = D.live_models()

PRESETS = {
    "Custom": None,
    "Motorcycle crash on Sheikh Zayed Rd, Friday 2 am": ("Two-wheeler (motorcycle/bicycle)", date(2026, 3, 6), time(2, 0), 25.2048, 55.2708),
    "Pedestrian hit in Deira, weekday evening": ("Pedestrian run-over", date(2026, 2, 10), time(19, 30), 25.2697, 55.3095),
    "Car hits barrier on Al Khail Rd, morning rush": ("Fixed-object collision", date(2026, 1, 13), time(8, 15), 25.1560, 55.3350),
    "Two cars collide in Dubai Marina, Saturday afternoon": ("Vehicle-vehicle collision", date(2026, 2, 14), time(15, 0), 25.0800, 55.1400),
}
if "loc" not in st.session_state:
    st.session_state.loc = (25.2048, 55.2708)

left, right = st.columns([1, 1.1], gap="large")
with left:
    with D.box():
        D.section("1 · Describe the collision")
        preset = st.selectbox("Quick scenario", list(PRESETS))
        p = PRESETS[preset]
        if p and st.session_state.get("last_preset") != preset:
            st.session_state.loc = (p[3], p[4])
        st.session_state.last_preset = preset
        types = sorted(train.collision_type.unique())
        ctype = st.selectbox("Collision type", types,
                             index=types.index(p[0]) if p else types.index("Vehicle-vehicle collision"))
        a, b = st.columns(2)
        day = a.date_input("Date", p[1] if p else date(2026, 3, 1))
        tm = b.time_input("Time", p[2] if p else time(17, 30), step=900)
    with D.box():
        D.section("2 · Click where it happened", "Orange dots are DBSCAN hotspot centres")
        lat, lon = st.session_state.loc
        if D.map_style() != "white-bg":
            fm = folium.Map(location=[lat, lon], zoom_start=12, tiles="CartoDB positron", control_scale=True)
            cent = M["hot"].centroids_.copy()
            cent["lat"] = cent.y_m / 110_574 + 25.0
            cent["lon"] = cent.x_m / (111_320 * np.cos(np.radians(25.0))) + 55.2
            for r in cent.itertuples():
                folium.CircleMarker([r.lat, r.lon], radius=4, color=D.ORANGE, weight=1, fill=True,
                                    fill_opacity=0.55).add_to(fm)
            folium.Marker([lat, lon], icon=folium.Icon(color="red", icon="exclamation-sign")).add_to(fm)
            out = st_folium(fm, height=380, width=None, returned_objects=["last_clicked"], key="map")
            if out and out.get("last_clicked"):
                new = (out["last_clicked"]["lat"], out["last_clicked"]["lng"])
                if np.hypot(new[0] - lat, new[1] - lon) > 1e-6:
                    st.session_state.loc = new
                    st.rerun()
        with st.expander("Type the location instead", expanded=D.map_style() == "white-bg"):
            a2, b2 = st.columns(2)
            nlat = a2.number_input("Latitude", 24.6, 25.4, float(lat), 0.001, format="%.4f")
            nlon = b2.number_input("Longitude", 54.8, 56.3, float(lon), 0.001, format="%.4f")
            if abs(nlat - lat) + abs(nlon - lon) > 5e-4:
                st.session_state.loc = (nlat, nlon)
                st.rerun()
        st.caption(f"📍 {lat:.4f}, {lon:.4f} · near **{nearest_area(lat, lon)[0]}**")

when = datetime.combine(day, tm)
rec = D.record(ctype, when, lat, lon)
Xb = data.base_features(train, rec)
H, lab = hotspots.hotspot_features(M["hot"], train, rec, is_train=False)
Xh = pd.concat([Xb, H], axis=1)[M["hasc_cols"]]
p_hasc = float(M["hasc"].predict_proba(Xh)[0])
thr = M["hasc"].threshold_
score = int(np.floor(p_hasc * 100))
serious = p_hasc >= thr

with right:
    cls = "serious" if serious else "minor"
    head = "HIGH PRIORITY · likely SERIOUS" if serious else "Normal priority · likely MINOR"
    action = ("Dispatch an ambulance together with the police patrol." if serious
              else "Send a police patrol; ambulance on request.")
    st.markdown(f'<div class="verdict {cls}"><div style="opacity:.85;font-size:.78rem;letter-spacing:.12em;font-weight:700">'
                f'HASC VERDICT · SCORE {score} / 100</div><div class="big">{head}</div><div>{action}</div></div>',
                unsafe_allow_html=True)
    st.write("")
    g1, g2 = st.columns([1, 1.35])
    with g1, D.box():
        col = D.ORANGE if serious else D.BLUE
        st.markdown(f"""
<div style="padding:6px 2px 0 2px">
  <div class="caption" style="margin:0;font-weight:600;letter-spacing:.06em;text-transform:uppercase;font-size:.72rem">Severity score</div>
  <div style="font-size:3.6rem;font-weight:800;color:{col};line-height:1.05;margin:6px 0 2px 0">{score}<span style="font-size:1.1rem;color:#8a94a3;font-weight:600"> / 100</span></div>
  <div style="position:relative;height:12px;border-radius:99px;background:linear-gradient(90deg,#dceafb 0%,#dceafb {thr*100:.0f}%,#fde3d4 {thr*100:.0f}%,#fde3d4 100%);margin:14px 0 6px 0">
    <div style="position:absolute;left:0;top:0;height:12px;width:{score}%;border-radius:99px;background:{col}"></div>
    <div style="position:absolute;left:calc({thr*100:.0f}% - 1px);top:-5px;width:3px;height:22px;background:#0f1b33;border-radius:2px"></div>
  </div>
  <div style="display:flex;justify-content:space-between;font-size:.75rem;color:#8a94a3"><span>0</span><span>▲ {thr*100:.0f}</span><span>100</span></div>
</div>""".replace("\n", ""), unsafe_allow_html=True)
        st.write("")
        st.caption(f"The call is flagged Serious when the score reaches {thr * 100:.0f}, the threshold tuned on 2024 data.")
    with g2, D.box():
        D.section("Why this verdict?", "Past serious share for collisions like this one")
        overall = train.is_serious.mean()
        t_rate = train[train.collision_type == ctype].is_serious.mean()
        band = train.time_of_day[train.hour == when.hour].iloc[0]
        tod = train[(train.collision_type == ctype) & (train.time_of_day == band)]
        tod_rate = tod.is_serious.mean() if len(tod) else t_rate
        place = H.hotspot_type_serious_rate.iloc[0]
        bars = pd.Series({"Dubai average": overall, "This type": t_rate,
                          "Type at this hour": tod_rate, "Type at this place": place})
        fig = go.Figure(go.Bar(x=bars.values * 100, y=bars.index, orientation="h",
                               marker_color=[D.GREY, D.BLUE, D.BLUE, D.ORANGE],
                               text=[f"{v:.0%}" for v in bars.values], textposition="outside", cliponaxis=False))
        fig.update_traces(hovertemplate="%{y}: %{x:.1f}% serious<extra></extra>")
        fig.update_layout(height=190, xaxis=dict(range=[0, max(60, bars.max() * 125)], showgrid=False, visible=False),
                          yaxis=dict(autorange="reversed", showgrid=False), margin=dict(t=0, b=0, l=0, r=10))
        D.chart(fig)
        if t_rate < 0.005:
            st.caption(f"{D.short(ctype)} collisions are almost never recorded as serious in the data, "
                       "so every model treats them as minor.")

    in_hs = int(lab[0]) >= 0
    c = st.columns(3)
    D.kpi(c[0], "In a hotspot", "Yes" if in_hs else "No", f"near {nearest_area(lat, lon)[0]}",
          "small accent" if in_hs else "small")
    D.kpi(c[1], "When", when.strftime("%a %H:%M"), "rush hour" if when.hour in (7, 8, 17, 18, 19) else
          ("weekend" if rec.is_weekend.iloc[0] else "weekday"), "small")
    D.kpi(c[2], "Nearest hotspot", f"{H.dist_hotspot_km.iloc[0]:.1f} km", "to its centre", "small")

    st.write("")
    D.section("What every model says")
    rows = []
    for name, m in M["base"].items():
        X = data.categorical_features(train, rec) if name == "Naive Bayes" else Xb
        rows.append((name, int(m.predict(X)[0])))
    rows.append((D.PROPOSED, int(serious)))
    cols = st.columns(2)
    for i, (n, v) in enumerate(rows):
        pill = "orange" if v else "blue"
        bold = "font-weight:700" if n == D.PROPOSED else ""
        cols[i % 2].markdown(f'<div class="card slim"><span style="{bold}">{n}</span>'
                             f'<span class="pill {pill}" style="font-size:.85rem">{"Serious" if v else "Minor"}</span></div>',
                             unsafe_allow_html=True)
