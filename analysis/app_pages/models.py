import numpy as np
import plotly.graph_objects as go
import streamlit as st

from src import dash as D

D.setup("Model comparison")
D.page_header("Model comparison",
              "Five methods, same features, same test set: every collision in 2025–2026, never seen in training. "
              "Serious is the positive class.", tag="Results · five metrics from class")
D.notes([
    "Top cards: HASC compared with the <b>best</b> class method on each metric. Green = HASC better.",
    "HASC wins Accuracy, Precision, Specificity and F1; the class methods catch more serious collisions but raise "
    "about a third of all minor calls as false alarms.",
    "Open <b>Confusion matrices</b> to show the trade-off in actual numbers of calls.",
])

res = D.load_results()
e1 = res["E1"].reindex(D.METHODS)
best = e1.drop(D.PROPOSED)

c = st.columns(5)
for col, m in zip(c, D.METRICS):
    v, b = e1.loc[D.PROPOSED, m], best[m].max()
    delta = v - b
    D.kpi(col, m, f"{v:.3f}", f"HASC · best class method {b:.3f} "
          f"(<b style='color:{'#0a7a4f' if delta >= 0 else '#b42318'}'>{delta:+.3f}</b>)",
          "accent" if delta >= 0 else "blue")
st.write("")
st.markdown(f'<div class="banner"><span class="pill orange">Bottom line</span><span><b>HASC is the best overall model '
            f'(F1 {e1.loc[D.PROPOSED, "F1"]:.3f})</b> and cuts false "Serious" alarms by '
            f'<b>{1 - e1.loc[D.PROPOSED, "FP"] / best.FP.mean():.0%}</b>, at the cost of catching fewer serious collisions '
            f'(Recall {e1.loc[D.PROPOSED, "Recall"]:.2f} vs {best.Recall.max():.2f}).</span></div>',
            unsafe_allow_html=True)
st.write("")

tab1, tab2, tab3, tab4 = st.tabs([":material/bar_chart: Five metrics", ":material/grid_view: Confusion matrices",
                                  ":material/function: Metric definitions", ":material/science: Experiments"])

with tab1:
    a, b = st.columns([1.5, 1])
    with a, D.box():
        metric = st.segmented_control("Rank by", D.METRICS, default="F1") or "F1"
        s = e1[metric].sort_values()
        fig = go.Figure(go.Bar(x=s.values, y=s.index, orientation="h", text=[f"{v:.3f}" for v in s.values],
                               textposition="outside",
                               marker_color=[D.ORANGE if n == D.PROPOSED else D.GREY for n in s.index],
                               hovertemplate="<b>%{y}</b><br>" + metric + " = %{x:.3f}<extra></extra>"))
        fig.update_layout(height=340, xaxis_range=[0, 1.08], title=f"{metric} on the test set", yaxis=dict(showgrid=False))
        D.chart(fig)
    with b, D.box():
        fig = go.Figure()
        for n in D.METHODS:
            vals = list(e1.loc[n, D.METRICS]) + [e1.loc[n, D.METRICS[0]]]
            prop = n == D.PROPOSED
            fig.add_trace(go.Scatterpolar(r=vals, theta=D.METRICS + [D.METRICS[0]], name=n,
                                          line=dict(color=D.ORANGE if prop else None, width=3.5 if prop else 1.5),
                                          fill="toself" if prop else None,
                                          fillcolor="rgba(244,114,48,.12)" if prop else None, opacity=1 if prop else .75))
        fig.update_layout(height=400, polar=dict(radialaxis=dict(range=[0.3, 1], tickvals=[0.4, 0.6, 0.8, 1.0], tickfont_size=9, angle=90, tickangle=90)),
                          title="All five metrics at once", legend=dict(y=-0.12, orientation="h"),
                          colorway=["#257de0", "#00b894", "#6a4ce2", "#f2a600", D.ORANGE])
        D.chart(fig)
    show = e1[D.METRICS + ["TP", "FP", "FN", "TN", "fit_s"]].rename(columns={"fit_s": "Train time (s)"})
    st.dataframe(show.style.format({**{m: "{:.3f}" for m in D.METRICS}, "TP": "{:,.0f}", "FP": "{:,.0f}",
                                    "FN": "{:,.0f}", "TN": "{:,.0f}", "Train time (s)": "{:.1f}"})
                 .highlight_max(subset=D.METRICS, color="#fde3d4"), width="stretch")
    st.markdown(f"""
**What this shows**
- **HASC is best on Accuracy, Precision, Specificity and F1.** It raises about
  **{int(best.FP.mean() - e1.loc[D.PROPOSED, 'FP']):,} fewer false "Serious" alarms** than the class methods.
- The class methods catch more serious collisions (higher Recall) but flag about **a third of all minor collisions** as serious.
- The four class methods score almost the same, because with only type, time and place known at call time they all
  learn mostly the same rule: *collision type*.
""")

with tab2:
    pick = st.segmented_control("Method", D.METHODS, default=D.PROPOSED, key="cm_pick") or D.PROPOSED
    cols = st.columns([1, 1])
    for col, n in zip(cols, [pick, "Decision Tree" if pick != "Decision Tree" else "SVM"]):
        r = e1.loc[n]
        cm = np.array([[r.TN, r.FP], [r.FN, r.TP]])
        rn = cm / cm.sum(axis=1, keepdims=True)
        txt = [[f"<b>{cm[i, j]:,.0f}</b><br>{rn[i, j]:.0%}" for j in range(2)] for i in range(2)]
        labels = [["True negative", "False positive"], ["False negative", "True positive"]]
        fig = go.Figure(go.Heatmap(z=rn, x=["Predicted Minor", "Predicted Serious"], y=["Actual Minor", "Actual Serious"],
                                   text=txt, texttemplate="%{text}", textfont_size=16, colorscale=D.BLUES, zmin=0, zmax=1,
                                   showscale=False, customdata=labels, xgap=3, ygap=3,
                                   hovertemplate="%{customdata}<br>%{z:.1%} of the actual class<extra></extra>"))
        fig.update_layout(height=380, title=n + ("  (comparison)" if n != pick else ""),
                          yaxis=dict(autorange="reversed", showgrid=False), xaxis=dict(showgrid=False, side="bottom"))
        with col, D.box():
            D.chart(fig)
    st.caption("Row percentages: the share of each actual class that the model put in each column.")

with tab3:
    st.markdown("All five metrics come from the confusion matrix, as in the course's *Classification: Evaluation Metrics* lecture.")
    defs = [
        ("Accuracy", r"\text{Accuracy}=\frac{TP+TN}{TP+TN+FP+FN}", "Overall share correct. Misleading here: always saying *Minor* scores 82%."),
        ("Precision", r"\text{Precision}=\frac{TP}{TP+FP}", "Of the calls flagged Serious, how many really were. Low precision = wasted priority dispatches."),
        ("Recall (Sensitivity)", r"\text{Recall}=\frac{TP}{TP+FN}", "Of the truly serious collisions, how many were caught. Missing one is the costliest error."),
        ("Specificity", r"\text{Specificity}=\frac{TN}{TN+FP}", "Of the minor collisions, how many were correctly left at normal priority."),
        ("F1-score", r"F_1=\frac{2\cdot\text{Precision}\cdot\text{Recall}}{\text{Precision}+\text{Recall}}", "Balances precision and recall. Our main ranking metric."),
    ]
    for i in range(0, 5, 3):
        cols = st.columns(3)
        for col, (n, f, t) in zip(cols, defs[i:i + 3]):
            with col, D.box():
                st.markdown(f"**{n}**")
                st.latex(f)
                st.caption(t)

with tab4:
    e = st.segmented_control("Experiment", ["E2 · Class imbalance", "E3 · Ablation", "E5 · Stability over time",
                                            "E6 · Run time", "Threshold tuning", "Feature importance"],
                             default="E2 · Class imbalance") or "E2 · Class imbalance"
    if e.startswith("E2"):
        d = res["E2"]
        st.markdown("Decision Tree trained three ways. **Without imbalance handling it almost never predicts Serious.**")
        fig = go.Figure()
        for n, colr in zip(d.index, [D.GREY, D.BLUE, D.GREEN]):
            fig.add_bar(name=n, x=D.METRICS, y=d.loc[n, D.METRICS], marker_color=colr,
                        text=[f"{v:.2f}" for v in d.loc[n, D.METRICS]], textposition="outside")
        fig.update_layout(barmode="group", height=400, yaxis_range=[0, 1.1])
        D.chart(fig)
    elif e.startswith("E3"):
        d = res["E3"]
        st.markdown("Same ensemble and threshold tuning, **with and without the hotspot features** from DBSCAN.")
        fig = go.Figure()
        for n, colr in zip(d.index, [D.GREY, D.ORANGE]):
            fig.add_bar(name=n, x=D.METRICS, y=d.loc[n, D.METRICS], marker_color=colr,
                        text=[f"{v:.2f}" for v in d.loc[n, D.METRICS]], textposition="outside")
        fig.update_layout(barmode="group", height=400, yaxis_range=[0, 1.1])
        D.chart(fig)
        r0, r1 = d.iloc[0].Recall, d.iloc[1].Recall
        st.success(f"Hotspot features raise Recall from **{r0:.2f} to {r1:.2f}** at the same F1: about "
                   f"{(r1 - r0) * 100:.0f} more serious collisions caught out of every 100.", icon=":material/insights:")
    elif e.startswith("E5"):
        d = res["E5"]
        met = st.segmented_control("Metric", ["Recall", "F1"], default="F1", key="e5") or "F1"
        fig = go.Figure()
        for n in D.METHODS:
            s = d[d.Method == n]
            fig.add_trace(go.Scatter(x=s.Year.astype(str), y=s[met], mode="lines+markers", name=n,
                                     line=dict(width=3.5 if n == D.PROPOSED else 1.5,
                                               color=D.ORANGE if n == D.PROPOSED else None), marker_size=9))
        fig.update_layout(height=380, yaxis_title=met, colorway=["#257de0", "#00b894", "#6a4ce2", "#f2a600"])
        D.chart(fig)
        st.caption("Results hold on both test years separately; the ranking does not change.")
    elif e.startswith("E6"):
        d = e1[["fit_s", "predict_s"]]
        fig = go.Figure()
        fig.add_bar(name="Training", y=d.index, x=d.fit_s, orientation="h", marker_color=D.BLUE)
        fig.add_bar(name="Prediction (94k collisions)", y=d.index, x=d.predict_s, orientation="h", marker_color=D.GREEN)
        fig.update_layout(barmode="group", height=360, xaxis_title="seconds")
        D.chart(fig)
        st.caption("K-NN trains instantly but is the slowest to predict, because it compares every new collision "
                   "with the stored ones. HASC trains 40 trees but predicts in well under a second.")
    elif e == "Threshold tuning":
        d = res["threshold_curve"]
        thr = res["settings"][D.PROPOSED]["threshold"]
        fig = go.Figure(go.Scatter(x=d.threshold, y=d.F1, mode="lines", line=dict(color=D.BLUE, width=3)))
        fig.add_vline(x=thr, line_dash="dash", line_color=D.ORANGE)
        fig.add_annotation(x=thr, y=d.F1.min(), text=f"chosen {thr:.2f}", showarrow=False, xanchor="right", xshift=-6,
                           yanchor="bottom", font=dict(color=D.ORANGE, size=12), bgcolor="white")
        fig.update_layout(height=360, xaxis_title="decision threshold", yaxis_title="F1 on validation year 2024")
        D.chart(fig)
        st.caption("HASC is trained on 2018–2023, the threshold is picked on 2024, then the model is refit on 2018–2024.")
    else:
        imp = res["importance"].head(12)[::-1]
        hot = {"in_hotspot", "hotspot_size", "dist_hotspot_km", "hotspot_serious_rate", "hotspot_type_serious_rate",
               "grid_serious_rate"}
        fig = go.Figure(go.Bar(x=imp.values, y=[D.feature_name(i) for i in imp.index], orientation="h",
                               marker_color=[D.ORANGE if i in hot else D.GREY for i in imp.index]))
        fig.update_layout(height=430, xaxis_title="importance (mean decrease in impurity)",
                          title="HASC feature importance (orange = hotspot features)")
        D.chart(fig)
