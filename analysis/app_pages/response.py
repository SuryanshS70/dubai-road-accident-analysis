import numpy as np
import plotly.graph_objects as go
import streamlit as st

from src import dash as D

D.setup("Ambulance planning")
D.page_header("Ambulance planning",
              "Where should ambulances wait so they are close to where serious collisions happen? K-means on the "
              "locations of serious collisions places each standby point at the centre of its zone.",
              tag="Emergency response · K-means")
D.notes([
    "Each blue marker is a suggested ambulance standby point; the orange heat is where serious collisions happen.",
    "Drag <b>k</b> from 6 to 18 and watch the share within 5 km rise; the coverage curve shows diminishing returns.",
    "The busiest hour per point tells dispatch when that position matters most.",
])

with D.box():
    a, b, c = st.columns(3)
    k = a.slider("Standby points (k)", 4, 25, 12)
    yr = b.slider("Serious collisions from", 2018, 2026, (2023, 2026))
    radius = c.select_slider("Response radius", [2, 3, 5, 8, 10], value=5, format_func=lambda v: f"{v} km")

with st.spinner("Running K-means..."):
    pts, dist, ser = D.standby(k, yr[0], yr[1])

cov = (dist <= radius).mean()
c = st.columns(4)
D.kpi(c[0], "Serious collisions", f"{len(dist):,}", f"{yr[0]}–{yr[1]}", "blue")
D.kpi(c[1], "Average distance", f"{dist.mean():.1f} km", "to the nearest standby point", "accent")
D.kpi(c[2], f"Within {radius} km", f"{cov:.0%}", "of serious collisions", "accent")
D.kpi(c[3], "Farthest 10%", f"> {np.quantile(dist, 0.9):.1f} km", "need extra cover", "blue")
st.write("")

left, right = st.columns([1.6, 1])
with left, D.card("Standby points and serious-collision density"):
    fig = go.Figure()
    fig.add_trace(go.Densitymap(lat=ser.lat, lon=ser.lon, radius=3, showscale=False, opacity=0.75,
                                colorscale=[[0, "rgba(244,114,48,0)"], [0.15, "rgba(244,114,48,0.35)"],
                                            [0.5, "rgba(244,114,48,0.75)"], [1, "#8a2a07"]], zmax=60,
                                name="Serious collisions", hoverinfo="skip"))
    fig.add_trace(go.Scattermap(lat=pts.lat, lon=pts.lon, mode="markers+text", text=[str(i) for i in range(1, len(pts) + 1)],
                                textfont=dict(color="white", size=12), name="Standby point",
                                marker=dict(size=26, color=D.BLUE), customdata=pts[["serious_collisions", "mean_distance_km", "peak_hour", "area"]],
                                hovertemplate=("<b>Standby point %{text} · %{customdata[3]}</b><br>Serves %{customdata[0]:,} serious collisions<br>"
                                               "Average distance %{customdata[1]:.1f} km<br>Busiest at %{customdata[2]}:00<extra></extra>")))
    fig.update_layout(map=dict(style=D.map_style(), center=D.MAP_CENTER, zoom=9.5), height=640,
                      margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
    D.chart(fig, is_map=True)
with right, D.card("Coverage curve", "How many standby points do we need?"):
    ks = list(range(4, 26, 3))
    covs = []
    for kk in ks:
        _, dd, _ = D.standby(kk, yr[0], yr[1])
        covs.append((dd <= radius).mean() * 100)
    fig = go.Figure(go.Scatter(x=ks, y=covs, mode="lines+markers", line=dict(color=D.BLUE, width=3), marker_size=8,
                               hovertemplate="k = %{x}: %{y:.0f}% within " + f"{radius} km<extra></extra>"))
    fig.add_vline(x=k, line_dash="dash", line_color=D.ORANGE)
    fig.update_layout(height=230, margin=dict(t=10), xaxis_title="standby points (k)", yaxis_title=f"% within {radius} km", yaxis_range=[0, 100])
    D.chart(fig)
with right, D.card("Standby points"):
    t = pts[["area", "serious_collisions", "mean_distance_km", "peak_hour"]].copy()
    t.index = t.index + 1
    st.dataframe(t, height=250, width="stretch", column_config={
        "area": st.column_config.TextColumn("Area (approx.)"),
        "serious_collisions": st.column_config.ProgressColumn("Serious served", format="%d", min_value=0,
                                                              max_value=int(t.serious_collisions.max())),
        "mean_distance_km": st.column_config.NumberColumn("Avg km", format="%.1f"),
        "peak_hour": st.column_config.NumberColumn("Busiest", format="%d:00")})
st.info("Each point's **busiest hour** tells dispatch when that standby location matters most. Distances are straight-line, "
        "so real driving distances will be somewhat longer.", icon=":material/info:")
