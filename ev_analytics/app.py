import os
import base64
import streamlit as st

st.set_page_config(
    page_title="India EV Intelligence Assistant",
    page_icon="🔋",
    layout="wide"
)

st.markdown("""
<style>
[data-testid="stSidebar"] {display: none;}
</style>
""", unsafe_allow_html=True)

def render_feature_card(icon, title, desc):
    st.markdown(f"""
    <div style="background:#EAF6F0; border:1px solid #C9E6D7; border-radius:10px; padding:20px; height:170px; display:flex; flex-direction:column; justify-content:flex-start;">
        <div style="font-size:28px; margin-bottom:8px;">{icon}</div>
        <div style="font-size:16px; font-weight:700; color:#1C2621; margin-bottom:6px;">{title}</div>
        <div style="font-size:13.5px; color:#5E6F67; line-height:1.4;">{desc}</div>
    </div>
    """, unsafe_allow_html=True)

def render_step(number, text):
    st.markdown(f"""
    <div style="background:#EAF6F0; border:1px solid #C9E6D7; border-radius:10px; padding:20px; min-height:120px; text-align:center;">
        <div style="width:36px; height:36px; border-radius:50%; background:#4FA683; color:#FFFFFF;
                    font-weight:800; font-size:16px; display:flex; align-items:center; justify-content:center;
                    margin:0 auto 12px;">{number}</div>
        <div style="font-size:14px; color:#2B3A35; line-height:1.4;">{text}</div>
    </div>
    """, unsafe_allow_html=True)

# ---- Hero ----
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
image_path = BASE_DIR / "ev_photo.jpg"
st.write("Image path:", image_path)
st.write("Image exists:", image_path.exists())

if os.path.exists(image_path):
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    img_html = f'<img src="data:image/jpeg;base64,{img_b64}" style="width:100%; height:100%; object-fit:cover; border-radius:10px;">'
else:
    img_html = '<div style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;color:#8FA69B;font-size:13px;">Add ev_photo.jpg to this folder</div>'

st.markdown(f"""
<div style="background:#EAF6F0; border:1px solid #C9E6D7; border-radius:12px; padding:40px;
            display:flex; align-items:center; justify-content:space-between; gap:32px;
            flex-wrap:wrap; margin-bottom:12px;">
    <div style="flex:1 1 420px; min-width:0;">
        <div style="font-size:38px; font-weight:800; color:#1C2621; margin-bottom:8px;">🔋 India EV Intelligence Assistant</div>
        <p style="font-size:16px; color:#5E6F67; margin:0;">Explore India's electric vehicle adoption and charging infrastructure using natural language.</p>
    </div>
    <div style="flex:0 0 300px; width:300px; height:190px; border-radius:10px; overflow:hidden;">
        {img_html}
    </div>
</div>
""", unsafe_allow_html=True)

col = st.columns([1, 1, 1])[1]
with col:
    if st.button("Start Exploring →", type="primary", use_container_width=True):
        st.switch_page("pages/1_Ask_the_Data.py")

st.write("")

# ---- What can you explore? ----
st.markdown("## What can you explore?")
f1, f2, f3, f4 = st.columns(4)
with f1:
    render_feature_card("🚗", "EV Adoption Trends", "Track how electric vehicle registrations have grown across India, year by year.")
with f2:
    render_feature_card("⚡", "Charging Infrastructure", "See how the public charging network compares to EV growth, state by state.")
with f3:
    render_feature_card("📈", "State-wise Growth", "Find which states are adopting EVs fastest — and which are falling behind.")
with f4:
    render_feature_card("📊", "EV Market Share", "Break down adoption by vehicle category: two-wheelers, three-wheelers and more.")

st.write("")

# ---- How it works ----
st.markdown("## How it works")
s1, s2, s3 = st.columns(3)
with s1:
    render_step(1, "Ask a question in natural language.")
with s2:
    render_step(2, "Gemini generates and executes a validated SQL query.")
with s3:
    render_step(3, "Explore results and optionally generate AI insights.")

st.write("")

# ---- Technology stack ----
st.markdown("## Technology stack")
tech_items = ["Python", "PostgreSQL", "Gemini API", "LangChain", "Streamlit", "Pandas"]
tech_html = "".join(
    f'<span style="display:inline-block; background:#DCF2E8; color:#1F4A3B; '
    f'border:1px solid #B9E3D0; border-radius:999px; padding:6px 16px; margin:4px; '
    f'font-size:13.5px; font-weight:600;">{t}</span>'
    for t in tech_items
)
st.markdown(tech_html, unsafe_allow_html=True)

st.write("")
st.divider()

# ---- Footer ----
st.caption("Data: Vahan registrations & public EVPCS installations, 2020–2026 · PostgreSQL + Gemini 2.5 Flash")
st.caption("India EV Adoption & Charging Infrastructure Gap Analytics — a portfolio data analytics project.")
st.markdown(
    '[View source on GitHub](https://github.com/Jyoti752004/India-EV-Intelligence-Assistant)'
)
