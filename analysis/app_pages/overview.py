import streamlit as st

from src import dash as D

D.setup("Overview")
df, train, test = D.load_data()
res = D.load_results()
e1 = res["E1"]
h = D.fitted_hotspots()
best = e1.drop(D.PROPOSED)
fewer = int(best.FP.mean() - e1.loc[D.PROPOSED, "FP"])

D.notes([
    "Problem: Dubai Police receive hundreds of collision reports a day; not all need an ambulance straight away.",
    "We ask two questions: <b>how serious</b> is a new collision likely to be, and <b>where</b> should ambulances wait?",
    "Walk through the pages left to right: data → hotspots → our method → results → live demo → ambulance plan.",
])

st.markdown(f"""
<div class="hero">
  <div class="tag">CS F415 DATA MINING · PROJECT SUBMISSION 2</div>
  <h1>Road Accident Hotspot Analysis in Dubai</h1>
  <p>When a collision is reported, can we tell at once whether it is likely to be <b>serious</b>, so the most urgent
  calls get an ambulance first? And where should ambulances wait? We mine eight years of Dubai Police incident data
  with four classic methods and one proposed model.</p>
  <div class="meta"><span><b>{len(df):,}</b> labelled collisions</span><span><b>2018–2026</b> Dubai Police / Data.Dubai</span>
  <span><b>5</b> methods · <b>5</b> metrics</span></div>
</div>""", unsafe_allow_html=True)

c = st.columns(5)
D.kpi(c[0], "Collisions", f"{len(df):,}", "Aug 2018 – Oct 2026")
D.kpi(c[1], "Serious share", f"{df.is_serious.mean():.1%}", "Minor vs Serious target")
D.kpi(c[2], "Hotspots", f"{h.n_clusters_}", "DBSCAN · eps 200 m")
D.kpi(c[3], "Best F1 · HASC", f"{e1.loc[D.PROPOSED, 'F1']:.3f}", f"best class method {best.F1.max():.3f}", "accent")
D.kpi(c[4], "Fewer false alarms", f"{fewer:,}", "on 2025–26 test data", "accent")

st.write("")
D.section("Key findings")
f = st.columns(4)
summ, hs, _ = D.dbscan_live(200, 150, 2018, 2024)
top3 = ", ".join(list(dict.fromkeys(hs.area.head(8)))[:3])
_, dist, _ = D.standby(12, 2023, 2026)
items = [
    ("~50%", "of pedestrian and two-wheeler collisions are serious, against under 2% of collisions with fixed objects. "
             "Collision type is the strongest signal."),
    (f"{summ['share_in_hotspots']:.0%}", f"of collisions fall inside {summ['hotspots']} DBSCAN hotspots that cover a small "
                                         f"part of the city, led by {top3}."),
    (f"{fewer:,}", "fewer false 'Serious' alarms from HASC than the class methods, with the best Accuracy, Precision, "
                   "Specificity and F1."),
    (f"{(dist <= 5).mean():.0%}", "of serious collisions (2023–26) lie within 5 km of one of 12 suggested ambulance "
                                  "standby points."),
]
for col, (n, t) in zip(f, items):
    col.markdown(f'<div class="finding"><div class="n">{n}</div><div class="t">{t}</div></div>', unsafe_allow_html=True)

st.write("")
with D.card("How it works", "From the raw police log to decisions for emergency response. Orange = the proposed method."):
    st.graphviz_chart("""
digraph G {
  rankdir=LR; bgcolor="transparent"; nodesep=0.3; ranksep=0.35; pad=0.1;
  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=15, color="#d5dbe3", fillcolor="white", margin="0.2,0.12", penwidth=1.3];
  edge [color="#9aa5b1", arrowsize=0.8, penwidth=1.3];
  raw  [label="Dubai Police log\\n757,305 records"];
  pre  [label="Preprocessing\\n442,690 collisions"];
  split[label="Time split\\ntrain 2018–24\\ntest 2025–26"];
  db   [label="DBSCAN\\nhotspots", fillcolor="#fde3d4", color="#f47230"];
  hf   [label="Hotspot\\nfeatures", fillcolor="#fde3d4", color="#f47230"];
  ens  [label="Cost-sensitive\\nbagged trees", fillcolor="#fde3d4", color="#f47230"];
  base [label="DT · K-NN\\nNB · SVM"];
  ev   [label="5 metrics", fillcolor="#dceafb", color="#257de0"];
  er   [label="Ambulance\\nplanning", fillcolor="#dceafb", color="#257de0"];
  raw -> pre -> split; split -> db -> hf -> ens -> ev; split -> base -> ev; ev -> er; db -> er [style=dashed, constraint=false];
}
""", width="stretch")

st.write("")
D.section("The five methods", "Four classification methods from the course, compared with the proposed model.")
cols = st.columns(5)
info = [
    ("Decision Tree", "Class method", "Readable if-then rules, weighted for the 13% Serious class.", "grey", ""),
    ("K-NN", "Class method", "Votes of the most similar past collisions, trained on a balanced sample.", "grey", ""),
    ("Naive Bayes", "Class method", "Probabilistic model on categorical features with equal class priors.", "grey", ""),
    ("SVM", "Class method", "Linear maximum-margin separator on scaled features, class-weighted.", "grey", ""),
    ("HASC", "Proposed", "DBSCAN hotspots → hotspot features → cost-sensitive bagged trees with a tuned threshold.",
     "orange", "proposed"),
]
for col, (n, kind, txt, pill, cls) in zip(cols, info):
    col.markdown(f'<div class="card {cls}"><span class="pill {pill}">{kind}</span><div class="ttl" style="margin-top:10px">{n}</div>'
                 f'<div class="caption">{txt}</div></div>', unsafe_allow_html=True)

with st.spinner("Warming up the live models (first launch only)..."):
    D.live_models()
