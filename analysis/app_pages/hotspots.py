import plotly.graph_objects as go
import streamlit as st

from src import dash as D

D.setup("Hotspot discovery")
D.page_header("Hotspot discovery",
              "DBSCAN groups collisions that happen close together into hotspots of any shape and labels isolated "
              "collisions as noise. Move the sliders: the clustering reruns live on the real data.",
              tag="Stage 1 of the proposed method · DBSCAN")
D.notes([
    "DBSCAN needs no number of clusters, finds any shape (junctions, road stretches) and ignores isolated crashes.",
    "Live demo: drag <b>eps</b> down to 100 m, hotspots split into many small ones; drag up to 400 m and they merge.",
    "Hover a bubble: it shows the area, collisions, serious share, peak hour and main collision type.",
])

with D.box():
    c1, c2, c3 = st.columns(3)
    eps = c1.slider("eps · radius (metres)", 100, 400, 200, 25,
                    help="Two collisions are neighbours if they are closer than this.")
    ms = c2.slider("min_samples · collisions", 50, 400, 150, 25,
                   help="How many collisions must fall within eps to form a dense core point.")
    yr = c3.slider("Years", 2018, 2026, (2018, 2024), help="The model uses 2018–2024 (training years).")

with st.spinner("Running DBSCAN..."):
    summ, hs, bg = D.dbscan_live(eps, ms, yr[0], yr[1])

c = st.columns(4)
D.kpi(c[0], "Hotspots", f"{summ['hotspots']}", f"eps {eps} m · min_samples {ms}", "accent")
D.kpi(c[1], "Collisions inside hotspots", f"{summ['share_in_hotspots']:.0%}", "the rest is noise", "accent")
D.kpi(c[2], "Silhouette score", f"{summ['silhouette']:.2f}", "cluster separation (−1 to 1)")
D.kpi(c[3], "Top hotspot", hs.area.iloc[0] if len(hs) else "–",
      f"{hs.collisions.iloc[0]:,} collisions" if len(hs) else "", "small")
st.write("")

left, right = st.columns([1.6, 1])
with left, D.card("Hotspot map", "Bubble size = collisions · colour = share that is serious"):
    show_bg = st.toggle("Show individual collisions", value=True)
    fig = go.Figure()
    if show_bg:
        b = bg[bg.h < 0]
        fig.add_trace(go.Scattermap(lat=b.lat, lon=b.lon, mode="markers", name="Not in a hotspot",
                                    marker=dict(size=3, color="#7b8794", opacity=0.22), hoverinfo="skip"))
        b = bg[bg.h >= 0]
        fig.add_trace(go.Scattermap(lat=b.lat, lon=b.lon, mode="markers", name="In a hotspot",
                                    marker=dict(size=3, color=D.ORANGE, opacity=0.3), hoverinfo="skip"))
    if len(hs):
        size = 8 + 32 * (hs.collisions / hs.collisions.max()) ** 0.5
        fig.add_trace(go.Scattermap(
            lat=hs.lat, lon=hs.lon, mode="markers", name="Hotspot",
            marker=dict(size=size, color=hs.serious_rate * 100, colorscale=D.SEQ, cmin=0,
                        cmax=max(30, hs.serious_rate.max() * 100), opacity=0.9,
                        colorbar=dict(title=dict(text="% serious", side="top"), thickness=10, len=0.5, x=0.99,
                                      outlinewidth=0, bgcolor="rgba(255,255,255,.8)")),
            customdata=hs[["collisions", "serious", "peak_hour", "main_type", "area"]].assign(rank=hs.index).values,
            hovertemplate=("<b>#%{customdata[5]} · %{customdata[4]}</b><br>%{customdata[0]:,} collisions · "
                           "%{customdata[1]:,} serious (%{marker.color:.0f}%)<br>Peak hour %{customdata[2]}:00<br>"
                           "Mostly: %{customdata[3]}<extra></extra>")))
    fig.update_layout(map=dict(style=D.map_style(), center=D.MAP_CENTER, zoom=9.6), height=600,
                      margin=dict(l=0, r=0, t=0, b=0), legend=dict(x=0.01, y=0.99, bgcolor="rgba(255,255,255,.9)"))
    D.chart(fig, is_map=True)
with right, D.card("Top hotspots", "Ranked by severity score (Minor = 1, Serious = 3)"):
    t = hs.head(15)[["area", "collisions", "serious_rate"]].copy()
    st.dataframe(t, height=563, width="stretch", column_config={
        "area": st.column_config.TextColumn("Area (approx.)", width="medium"),
        "_index": st.column_config.NumberColumn("#", width="small"),
        "collisions": st.column_config.ProgressColumn("Collisions", format="%d", min_value=0, width="medium",
                                                      max_value=int(hs.collisions.max()) if len(hs) else 1),
        "serious_rate": st.column_config.NumberColumn("Serious", format="percent", width="small")})

st.write("")
e4 = D.load_results()["E4"].copy()
e4["setting"] = e4.eps_m.astype(int).astype(str) + " m<br>" + e4.min_samples.astype(int).astype(str) + " pts"
cols = [D.ORANGE if (e, m) == (200, 150) else D.GREY for e, m in zip(e4.eps_m, e4.min_samples)]
a, b = st.columns(2)
with a, D.card("Coverage by setting", "Share of collisions inside a hotspot (experiment E4)"):
    fig = go.Figure(go.Bar(x=e4.setting, y=e4.share_in_hotspots * 100, marker_color=cols,
                           text=[f"{v:.0%}" for v in e4.share_in_hotspots], textposition="outside", cliponaxis=False))
    fig.update_layout(height=290, yaxis_title="% in hotspots", yaxis_range=[0, 75], margin=dict(t=10), xaxis_tickangle=0)
    D.chart(fig)
with b, D.card("Separation by setting", "Silhouette score; higher means better-separated hotspots"):
    fig = go.Figure(go.Bar(x=e4.setting, y=e4.silhouette, marker_color=cols,
                           text=[f"{v:.2f}" for v in e4.silhouette], textposition="outside", cliponaxis=False))
    fig.update_layout(height=290, yaxis_title="silhouette", margin=dict(t=10), xaxis_tickangle=0)
    D.chart(fig)
st.info("**Chosen: eps = 200 m, min_samples = 150** (orange). It has the best silhouette among the settings that still "
        "cover more than half of all collisions. DBSCAN is fitted on training years only. Area names are the nearest "
        "well-known district and are approximate.", icon=":material/check_circle:")
