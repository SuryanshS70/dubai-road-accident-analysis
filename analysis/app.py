"""Interactive demo dashboard.   Run:  python -m streamlit run app.py"""
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
st.set_page_config(page_title="Dubai Collisions · Severity & Emergency Response",
                   page_icon=str(HERE / "assets" / "icon.svg"), layout="wide", initial_sidebar_state="expanded")
st.logo(str(HERE / "assets" / "logo.svg"), size="large", icon_image=str(HERE / "assets" / "icon.svg"))

pages = {
    "Story": [
        st.Page("app_pages/overview.py", title="Overview", icon=":material/space_dashboard:", default=True),
        st.Page("app_pages/explore.py", title="Data explorer", icon=":material/query_stats:"),
    ],
    "Method": [
        st.Page("app_pages/hotspots.py", title="Hotspot discovery", icon=":material/scatter_plot:"),
        st.Page("app_pages/method.py", title="How HASC works", icon=":material/account_tree:"),
        st.Page("app_pages/models.py", title="Model comparison", icon=":material/leaderboard:"),
    ],
    "Impact": [
        st.Page("app_pages/simulator.py", title="Live triage simulator", icon=":material/emergency:"),
        st.Page("app_pages/response.py", title="Ambulance planning", icon=":material/local_hospital:"),
    ],
}
nav = st.navigation(pages)

with st.sidebar:
    st.markdown('<div class="side-label">Demo settings</div>', unsafe_allow_html=True)
    if "basemap" not in st.session_state:
        st.session_state.basemap = "Street map"
    st.radio("Base map", ["Street map", "Plain (offline)"], key="basemap",
             help="Street maps need internet. Use Plain if the venue has no Wi-Fi.")
    st.toggle("Presenter notes", key="presenter_notes", help="Shows talking points at the top of each page.")
    st.markdown('<div class="side-foot"><b>CS F415 · Data Mining</b><br>Project Submission 2<br>'
                'Ramsha Ansari · Suryansh Sharma · Taha</div>', unsafe_allow_html=True)
nav.run()
