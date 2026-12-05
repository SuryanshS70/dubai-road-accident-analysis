import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import dash as D

D.setup("Data explorer")
D.page_header("Data explorer", "What kind of collisions turn serious, and when? Filter the cleaned Dubai Police "
              "collision log by year and collision type.", tag="Exploration")
D.notes([
    "Point at the severity chart: pedestrians and two-wheelers are about half serious, fixed-object collisions almost never.",
    "Switch the heatmap to <b>Serious share</b>: late-night hours are the most dangerous per collision.",
    "Show the monthly trend: the serious share rises over time, so the test years are harder.",
])

df, _, _ = D.load_data()
with D.box():
    f1, f2 = st.columns([1, 2])
    yr = f1.slider("Years", 2018, 2026, (2018, 2026))
    types = sorted(df.collision_type.unique())
    sel = f2.multiselect("Collision types", types, default=[], placeholder="All collision types")
d = df[df.year.between(*yr) & df.collision_type.isin(sel or types)]

c = st.columns(4)
D.kpi(c[0], "Collisions", f"{len(d):,}", f"{yr[0]}–{yr[1]}")
D.kpi(c[1], "Serious", f"{d.is_serious.sum():,}", f"{d.is_serious.mean():.1%} of collisions", "accent")
peak = d[d.is_serious == 1].hour.mode()
D.kpi(c[2], "Peak hour for serious", f"{int(peak.iloc[0]):02d}:00" if len(peak) else "–", "most frequent hour")
top = d.groupby("collision_type").is_serious.sum().sort_values().index[-1] if len(d) else "–"
D.kpi(c[3], "Most serious cases", D.short(top), "type with the most serious collisions", "accent")
st.write("")

a, b = st.columns([1.15, 1])
with a, D.card("Severity by collision type", "Share of each type that is serious. Hover for the number of collisions."):
    g = d.groupby("collision_type").agg(n=("is_serious", "size"), rate=("is_serious", "mean")).reset_index()
    g = g.sort_values("rate")
    fig = go.Figure(go.Bar(x=g.rate * 100, y=g.collision_type.map(D.short), orientation="h",
                           marker=dict(color=g.rate, colorscale=D.SEQ, cmin=0, cmax=0.5), customdata=g.n,
                           text=[f"{r:.0%}" for r in g.rate], textposition="outside", cliponaxis=False,
                           hovertemplate="<b>%{y}</b><br>%{x:.1f}% serious<br>%{customdata:,} collisions<extra></extra>"))
    fig.update_layout(height=440, xaxis_title="% serious", xaxis_range=[0, max(60, g.rate.max() * 115)],
                      yaxis=dict(showgrid=False), margin=dict(t=10))
    D.chart(fig)
with b, D.card("Collision mix", "Share of all collisions by type"):
    g2 = d.collision_type.map(D.short).value_counts().reset_index()
    g2.columns = ["type", "n"]
    top6 = g2.head(6)
    other = g2.iloc[6:].n.sum()
    if other:
        top6 = pd.concat([top6, pd.DataFrame([{"type": "Other", "n": other}])], ignore_index=True)
    fig = go.Figure(go.Pie(labels=top6.type, values=top6.n, hole=0.62, sort=False,
                           marker=dict(colors=["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6a4ce2", "#c8ccd2"],
                                       line=dict(color="white", width=2)),
                           textinfo="percent", textposition="inside", insidetextorientation="horizontal",
                           texttemplate="%{percent:.0%}", textfont=dict(color="white", size=12),
                           hovertemplate="<b>%{label}</b><br>%{value:,} collisions (%{percent})<extra></extra>"))
    fig.update_layout(height=440, legend=dict(orientation="v", y=0.5, x=1.0), uniformtext_minsize=10,
                      uniformtext_mode="hide", margin=dict(t=10),
                      annotations=[dict(text=f"<b style='font-size:22px'>{len(d):,}</b><br>collisions", showarrow=False,
                                        font_size=13)])
    D.chart(fig)

with D.card("When do collisions happen?", "Hour of day × day of week."):
    mode = st.segmented_control("Show", ["Serious collisions", "All collisions", "Serious share (%)"],
                                default="Serious collisions", label_visibility="collapsed")
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    if mode == "Serious share (%)":
        t = d.pivot_table(index="day_of_week", columns="hour", values="is_serious", aggfunc="mean") * 100
        scale = D.SEQ
    else:
        src = d[d.is_serious == 1] if mode == "Serious collisions" else d
        t = src.pivot_table(index="day_of_week", columns="hour", values="is_serious", aggfunc="size")
        scale = D.BLUES
    t = t.reindex(days)
    fig = go.Figure(go.Heatmap(z=t.values, x=[f"{h:02d}" for h in t.columns], y=[x[:3] for x in t.index],
                               colorscale=scale, xgap=3, ygap=3, colorbar=dict(thickness=10, outlinewidth=0),
                               hovertemplate=("%{y} %{x}:00<br><b>%{z:.1f}% serious</b><extra></extra>"
                                              if mode == "Serious share (%)" else
                                              "%{y} %{x}:00<br><b>%{z:,.0f} " + ("serious collisions" if mode == "Serious collisions"
                                                                                 else "collisions") + "</b><extra></extra>")))
    fig.update_layout(height=300, xaxis=dict(showgrid=False, title="hour of day"),
                      yaxis=dict(showgrid=False, autorange="reversed"), margin=dict(t=10))
    D.chart(fig)

with D.card("Monthly trend", "Months the source feed marks as incomplete are left out."):
    m = d.copy()
    m["ym"] = m.datetime.dt.to_period("M").dt.to_timestamp()
    mm = m.groupby("ym").agg(n=("is_serious", "size"), rate=("is_serious", "mean")).reset_index()
    tab1, tab2 = st.tabs(["Collisions per month", "Serious share per month"])
    with tab1:
        fig = px.area(mm, x="ym", y="n", labels={"ym": "", "n": "collisions"})
        fig.update_traces(line_color=D.BLUE, line_width=2, fillcolor="rgba(37,125,224,.12)",
                          hovertemplate="%{x|%b %Y}: %{y:,} collisions<extra></extra>")
        fig.add_vrect(x0="2020-03-15", x1="2021-06-30", fillcolor="#eceff3", line_width=0, layer="below",
                      annotation_text="COVID period", annotation_position="top left", annotation_font_color=D.INK2)
        fig.update_layout(height=300, margin=dict(t=10))
        D.chart(fig)
    with tab2:
        fig = px.line(mm, x="ym", y=mm.rate * 100, labels={"ym": "", "y": "% serious"})
        fig.update_traces(line_color=D.ORANGE, line_width=2.5, hovertemplate="%{x|%b %Y}: %{y:.1f}% serious<extra></extra>")
        fig.update_layout(height=300, yaxis_title="% serious", margin=dict(t=10))
        D.chart(fig)
        st.caption("The serious share has risen over time, so the 2025–26 test years are harder than the training years.")
