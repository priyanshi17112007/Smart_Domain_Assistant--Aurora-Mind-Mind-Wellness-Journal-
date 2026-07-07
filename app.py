"""
app.py — AuroraMind (Bright / Pastel / Floral Streamlit Frontend)

Full, corrected single-file Streamlit frontend that integrates with your existing FastAPI backend (main.py)
without modifying it. This version fixes the issues you reported:
- URL-encodes email when calling /analytics/exit-report/{email}
- Replaces st.download_button with a safe download helper to avoid form/modal/duplicate-ID issues
- Provides a modal / expander fallback for older Streamlit versions
- Restores correct chat rendering and streaming behavior
- Uses local background image if present at ./assets/background.png (Image 2) or falls back to remote
- Keeps main.py and test_client.py unchanged
- To run:
    - Ensure backend running: uvicorn main:app --reload
    - Install deps: pip install streamlit httpx plotly
    - Run: streamlit run app.py
"""

import streamlit as st
import httpx
import time
import json
import uuid
import re
import base64
import html
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Any
import plotly.graph_objects as go
from urllib.parse import quote

# -----------------------------
# Configuration / Constants
# -----------------------------
BASE_URL = "http://127.0.0.1:8000"
PAGE_TITLE = "Aurora-Mind — Mind Wellness & Journal"
HEADER_FONT = "Great Vibes"
BODY_FONT = "Poppins"
DEFAULT_THEME = "light"
LOTTIE_WELCOME = "https://assets2.lottiefiles.com/packages/lf20_jtbfg2nb.json"
LOTTIE_THINKING = "https://assets4.lottiefiles.com/packages/lf20_usmfx6bp.json"
# Fallback remote background (only used if no local asset)
REMOTE_FLORAL_BG = "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1400&q=80"

st.set_page_config(page_title=PAGE_TITLE, layout="wide", initial_sidebar_state="expanded")

# -----------------------------
# Session state initialization
# -----------------------------
def init_state():
    if "theme" not in st.session_state:
        st.session_state.theme = DEFAULT_THEME
    if "auth" not in st.session_state:
        st.session_state.auth = {"status": False, "email": "", "name": "", "streak_days": 0}
    if "session_token" not in st.session_state:
        st.session_state.session_token = ""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = str(uuid.uuid4())[:8]
    if "loading" not in st.session_state:
        st.session_state.loading = False
    if "theme_applied" not in st.session_state:
        st.session_state.theme_applied = False

init_state()

# -----------------------------
# Utility functions
# -----------------------------
def now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"

def add_message(role: str, text: str):
    st.session_state.messages.append({
        "id": str(uuid.uuid4()),
        "role": role,
        "text": text,
        "ts": now_iso()
    })

def reset_conversation():
    st.session_state.messages = []
    st.session_state.conversation_id = str(uuid.uuid4())[:8]

def safe_html_escape(text: Optional[str]) -> str:
    if not text:
        return ""
    return html.escape(text).replace("&lt;code&gt;", "`").replace("&lt;/code&gt;", "`")

# -----------------------------
# Background helper: local asset preferred
# -----------------------------
def find_local_background_data_uri() -> Optional[str]:
    asset_dir = Path(__file__).parent / "assets"
    for name in ("background.png", "background.jpg", "background.jpeg", "bg.png", "bg.jpg"):
        p = asset_dir / name
        if p.exists():
            data = p.read_bytes()
            ext = p.suffix.lower().strip(".")
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
            b64 = base64.b64encode(data).decode("utf-8")
            return f"data:{mime};base64,{b64}"
    return None

# -----------------------------
# Inject assets: fonts, CSS, Lottie
# -----------------------------
def inject_assets():
    fonts_css = f"""
    <link href="https://fonts.googleapis.com/css2?family={BODY_FONT.replace(' ', '+')}:wght@300;400;600;700&family={HEADER_FONT.replace(' ','+')}&display=swap" rel="stylesheet">
    """
    st.markdown(fonts_css, unsafe_allow_html=True)

    bg_data = find_local_background_data_uri()
    background_value = bg_data if bg_data else REMOTE_FLORAL_BG

    css = f"""
    <style>
    :root {{
      --primary-1: linear-gradient(135deg,#FDD6E0,#F5E8FF 60%);
      --accent: linear-gradient(90deg,#FFB6C1,#C8A2FF);
      --glass: rgba(255,255,255,0.78);
      --muted: #6b7280;
      --card-radius: 16px;
      --card-padding: 18px;
    }}
    .stApp {{
      background-image: url("{background_value}");
      background-size: cover;
      background-position: center;
      background-attachment: fixed;
      font-family: '{BODY_FONT}', sans-serif;
      color: #2c2c2c;
    }}
    .page-overlay {{
      position: fixed; inset: 0; background: linear-gradient(180deg, rgba(255,250,245,0.42), rgba(255,243,245,0.12));
      pointer-events: none; z-index: 0;
    }}
    #MainMenu {{ visibility: hidden; }} footer {{ visibility: hidden; }} header {{ visibility: hidden; }}
    .glass-card {{
      background: linear-gradient(180deg, rgba(255,255,255,0.86), rgba(255,255,255,0.72));
      border-radius: var(--card-radius);
      padding: var(--card-padding);
      box-shadow: 0 8px 30px rgba(18, 24, 34, 0.08);
      border: 1px solid rgba(255,255,255,0.65);
      backdrop-filter: blur(6px) saturate(1.04);
    }}
    .float-subtle {{ transition: transform 0.42s, box-shadow 0.42s; }}
    .float-subtle:hover {{ transform: translateY(-8px); box-shadow: 0 22px 40px rgba(36,56,72,0.08); }}
    .chat-wrap {{ max-height: 62vh; overflow-y:auto; padding:10px; border-radius:12px; }}
    .msg-bubble {{ padding:12px 16px; border-radius:18px; margin:8px 6px; max-width:72%; line-height:1.45; font-size:15px; display:inline-block; }}
    .msg-user {{ background: linear-gradient(120deg,#ffdbe6,#ffeef6); color:#2b2b2b; margin-left:auto; box-shadow:0 8px 20px rgba(255,118,162,0.08); }}
    .msg-assistant {{ background: linear-gradient(120deg,#ffffff,#fff9fb); color:#222; margin-right:auto; box-shadow:0 8px 20px rgba(124,58,237,0.06); }}
    .msg-meta {{ font-size:12px; color:var(--muted); margin-top:6px; }}
    .typing-dots span {{ width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:6px;background:linear-gradient(180deg,#ffb3d9,#eecbff); animation: floatdot 1.2s infinite; opacity:0.9; }}
    @keyframes floatdot {{ 0%{{transform:translateY(0);opacity:0.35}} 50%{{transform:translateY(-6px);opacity:1}} 100%{{transform:translateY(0);opacity:0.35}} }}
    .chat-input textarea, .chat-input input {{ border-radius:14px !important; padding:12px !important; border:1px solid rgba(93,63,121,0.06) !important; background: rgba(255,255,255,0.9) !important; color:#111 !important; }}
    .send-btn {{ background: linear-gradient(90deg,#ffd1e6,#cdb6ff); color:#2b2b2b; border-radius:12px; padding:10px 14px; font-weight:600; border:none; }}
    .lotus-badge {{ width:48px;height:48px;border-radius:10px; display:flex;align-items:center;justify-content:center; background:linear-gradient(135deg,#ffb3d9,#cdb6ff); color:white; font-weight:700; }}
    .quote-card {{ font-style:italic; color:#6b7280; }}
    @media (max-width:880px) {{ .chat-wrap {{ max-height:48vh; }} }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
    lottie_script = "<script src='https://unpkg.com/@lottiefiles/lottie-player@latest/dist/lottie-player.js'></script>"
    st.markdown(lottie_script, unsafe_allow_html=True)

inject_assets()

# -----------------------------
# HTTP helpers (backend integration)
# -----------------------------
def open_auth_login():
    js = f"window.open('{BASE_URL}/auth/login', '_blank')"
    st.components.v1.html(f"<script>{js}</script>", height=0)

def post_session_token(token: str) -> Dict[str, Any]:
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(f"{BASE_URL}/auth/login", json={"session_token": token})
        resp.raise_for_status()
        return resp.json()

def stream_assistant_response(email: str, user_input: str):
    payload = {"email": email, "user_input": user_input}
    with httpx.Client(timeout=None) as client:
        with client.stream("POST", f"{BASE_URL}/assistant/stream", json=payload) as response_stream:
            if response_stream.status_code != 200:
                raise httpx.HTTPStatusError("Backend stream error", request=response_stream.request, response=response_stream)
            for chunk in response_stream.iter_text():
                yield chunk

def fetch_exit_report(email: str) -> Dict[str, Any]:
    """
    GET /analytics/exit-report/{email} with URL-encoded email to avoid non-printable chars in URL.
    """
    if not email:
        raise ValueError("No email provided for analytics request.")
    email_clean = email.strip()
    encoded = quote(email_clean, safe="")
    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{BASE_URL}/analytics/exit-report/{encoded}")
        resp.raise_for_status()
        return resp.json()

# -----------------------------
# Download helper (avoids st.download_button issues)
# -----------------------------
def download_json_link(data_obj: Any, filename: str, label: str, key: Optional[str] = None):
    """
    Render a safe download anchor/button for JSON data using data URI.
    Avoids st.download_button inside forms/modals and duplicate internal IDs.
    """
    json_bytes = json.dumps(data_obj, ensure_ascii=False, indent=2).encode("utf-8")
    b64 = base64.b64encode(json_bytes).decode("utf-8")
    href = f"data:application/json;base64,{b64}"
    # key is not used in the anchor; it's here if you want to ensure uniqueness in your code calls
    st.markdown(f"<a href='{href}' download='{filename}' style='text-decoration:none;'><button class='send-btn'>{label}</button></a>", unsafe_allow_html=True)

# -----------------------------
# Analytics parsing (safe)
# -----------------------------
def parse_analytics_report_text(report_text: str) -> Dict[str, Any]:
    parsed = {"raw": report_text, "entries": [], "overall": None}
    if not report_text:
        return parsed
    lines = report_text.splitlines()
    entry_pattern = re.compile(r"Entry\s*\d+.*\(([-+]?\d*\.\d+|[-+]?\d+)\)")
    for ln in lines:
        m = entry_pattern.search(ln)
        if m:
            try:
                parsed["entries"].append(float(m.group(1)))
            except:
                pass
    overall_pattern = re.compile(r"Overall Wellness Index Rating:\s*([-+]?\d*\.\d+|[-+]?\d+)")
    for ln in reversed(lines):
        m = overall_pattern.search(ln)
        if m:
            try:
                parsed["overall"] = float(m.group(1))
                break
            except:
                pass
    if not parsed["entries"]:
        paren_nums = re.findall(r"\(([-+]?\d*\.\d+|[-+]?\d+)\)", report_text)
        for p in paren_nums:
            try:
                parsed["entries"].append(float(p))
            except:
                pass
    return parsed

# -----------------------------
# Markdown -> HTML (assistant bubble)
# -----------------------------
def assistant_markdown_to_html(md_text: str) -> str:
    if md_text is None:
        return ""
    txt = html.escape(md_text)
    code_fence_re = re.compile(r"```(?:\w+)?\n([\s\S]*?)```")
    txt = code_fence_re.sub(lambda m: f"<pre style='background:rgba(0,0,0,0.04); padding:10px; border-radius:8px; font-family:monospace;'>{m.group(1)}</pre>", txt)
    txt = re.sub(r"`([^`]+)`", r"<code style='background:rgba(255,255,255,0.6); padding:2px 6px; border-radius:6px; font-family:monospace;'>\1</code>", txt)
    txt = re.sub(r"(^|\n)&gt; (.+)", r"\1<div style='border-left:3px solid rgba(255,182,193,0.5); padding-left:10px; color:#6b7280; margin:6px 0;'>\2</div>", txt)
    txt = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<a href='\2' target='_blank' style='color:#c084fc;'>\1</a>", txt)
    txt = txt.replace("\n", "<br/>")
    return txt

# -----------------------------
# Render messages (chat area)
# -----------------------------
def render_messages(container):
    html_parts = []
    for m in st.session_state.messages:
        ts = m.get("ts", "")
        ts_display = ts.replace("T", " ").split(".")[0]
        if m["role"] == "user":
            safe = html.escape(m["text"]).replace("\n", "<br/>")
            html_parts.append(f"<div style='display:flex; justify-content:flex-end;'><div class='msg-bubble msg-user'>{safe}<div class='msg-meta'>{ts_display}</div></div></div>")
        elif m["role"] == "assistant":
            safe_html = assistant_markdown_to_html(m["text"])
            html_parts.append(f"<div style='display:flex; justify-content:flex-start;'><div class='msg-bubble msg-assistant'>{safe_html}<div class='msg-meta'>{ts_display}</div></div></div>")
        else:
            safe = html.escape(m["text"]).replace("\n", "<br/>")
            html_parts.append(f"<div style='opacity:0.9; font-style:italic; margin:8px 6px;'>{safe}</div>")
    container.markdown("<div class='chat-wrap'>" + "".join(html_parts) + "</div>", unsafe_allow_html=True)

# -----------------------------
# Exit & Analytics UI (modal + fallback)
# -----------------------------
def _render_exit_analytics_body(email: str):
    st.markdown("<div style='display:flex; gap:12px; align-items:center;'>", unsafe_allow_html=True)
    st.markdown(f"<lottie-player src='{LOTTIE_THINKING}' background='transparent'  speed='1'  style='width:72px; height:72px;'  loop  autoplay></lottie-player>", unsafe_allow_html=True)
    st.markdown("<div><h3 style='margin:0;'>Fetching your weekly analytics</h3><div style='color:#6b7280;'>We will display the backend's report exactly as returned. Charts appear only if numeric metrics are present.</div></div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    placeholder = st.empty()
    try:
        with st.spinner("Contacting backend..."):
            resp = fetch_exit_report(email)
        report_text = resp.get("report") if isinstance(resp, dict) else str(resp)
        parsed = parse_analytics_report_text(report_text)

        placeholder.markdown("<div class='glass-card' style='margin-top:12px; padding:12px;'>", unsafe_allow_html=True)
        placeholder.markdown("<h4>Textual Report</h4>", unsafe_allow_html=True)
        placeholder.code(report_text, language=None)
        placeholder.markdown("</div>", unsafe_allow_html=True)

        if parsed.get("entries"):
            entries = parsed["entries"][::-1]
            st.markdown("<div style='display:flex; gap:12px; margin-top:12px;'>", unsafe_allow_html=True)
            with st.container():
                st.markdown("<div class='glass-card' style='padding:12px; flex:2;'>", unsafe_allow_html=True)
                st.markdown("<h4>Mood Trend</h4>", unsafe_allow_html=True)
                x = list(range(1, len(entries)+1))
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=x, y=entries, mode="lines+markers", line=dict(color="#f472b6", width=3), fill="tozeroy", fillcolor="rgba(245,158,255,0.12)"))
                fig.update_layout(margin=dict(l=6, r=6, t=10, b=6), height=260, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', xaxis_title="Entry (older → newer)", yaxis_title="Score")
                st.plotly_chart(fig, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("<div style='display:flex; gap:12px; margin-top:12px;'>", unsafe_allow_html=True)
            with st.container():
                st.markdown("<div class='glass-card' style='padding:12px; width:360px;'>", unsafe_allow_html=True)
                st.markdown("<h4>Wellness Gauge</h4>", unsafe_allow_html=True)
                overall = parsed.get("overall")
                avg_val = sum(entries) / len(entries) if entries else None
                gauge_val = overall if overall is not None else (avg_val if avg_val is not None else 0)
                min_range = min(entries) - 1 if entries else -5
                max_range = max(entries) + 1 if entries else 5
                if min_range == max_range:
                    min_range -= 1
                    max_range += 1
                gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=gauge_val,
                    gauge={
                        "axis": {"range": [min_range, max_range]},
                        "bar": {"color": "#f472b6"},
                        "steps": [
                            {"range": [min_range, (min_range+max_range)/3], "color": "#fed7aa"},
                            {"range": [(min_range+max_range)/3, 2*(min_range+max_range)/3], "color": "#fde68a"},
                            {"range": [2*(min_range+max_range)/3, max_range], "color": "#bbf7d0"}
                        ]
                    },
                    title={"text": "Wellness Index"}
                ))
                gauge.update_layout(margin=dict(l=6, r=6, t=10, b=6), height=220, paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(gauge, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)

                st.markdown("<div style='flex:1; display:flex; flex-direction:column; gap:10px;'>", unsafe_allow_html=True)
                st.markdown("<div class='glass-card' style='padding:12px;'>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:12px;color:#6b7280;'>Conversations</div><div style='font-weight:700;font-size:20px;'>{len(st.session_state.messages)}</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
                st.markdown("<div class='glass-card' style='padding:12px;'>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:12px;color:#6b7280;'>Entries (parsed)</div><div style='font-weight:700;font-size:20px;'>{len(entries)}</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

            insights = []
            if avg_val is not None:
                if avg_val > 1.0:
                    insights.append("Recent entries trend positively — consider reinforcing with gratitude journaling.")
                elif avg_val < -1.0:
                    insights.append("Recent entries trend lower — try a short grounding exercise and consider connecting with a friend.")
                else:
                    insights.append("Mood trend is relatively neutral; consistency will help surface micro-patterns.")
            if overall is not None:
                insights.append(f"Backend reported Overall Wellness Index: {overall}")
            if not insights:
                insights.append("No numeric insights could be derived.")

            st.markdown("<div class='glass-card' style='margin-top:12px;padding:12px;'>", unsafe_allow_html=True)
            st.markdown("<h4>AI-derived Insights (safe & conservative)</h4>", unsafe_allow_html=True)
            for it in insights:
                st.markdown(f"- {it}", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.info("No numeric analytics found in backend report. Showing textual report only.")

        # Use safe download helper (avoids st.download_button form issues)
        download_json_link(resp, "aurora_exit_report.json", "Download Report JSON", key=f"report-{uuid.uuid4().hex}")

    except httpx.HTTPStatusError as he:
        st.error(f"Failed to fetch analytics: {he.response.text if he.response is not None else str(he)}")
    except Exception as e:
        st.error(f"Error fetching analytics: {e}")

def show_exit_analytics_modal(email: str):
    """
    Use st.modal when available; otherwise fall back to an expander for older Streamlit versions.
    """
    if hasattr(st, "modal"):
        with st.modal("Exit & Analytics", clear_on_close=False):
            _render_exit_analytics_body(email)
    else:
        with st.expander("Exit & Analytics", expanded=True):
            _render_exit_analytics_body(email)

# -----------------------------
# Sidebar UI
# -----------------------------
def sidebar_ui():
    st.sidebar.markdown("<div class='glass-card side-section'>", unsafe_allow_html=True)
    st.sidebar.markdown(
        f"""
        <div style='display:flex; gap:12px; align-items:center;'>
            <div class='lotus-badge'>🌸</div>
            <div>
                <div style='font-family:{HEADER_FONT}, cursive; font-size:20px; font-weight:700;'>AuroraMind</div>
                <div style='font-size:12px; color:#6b7280;'>Mind Wellness & Journal Assistant</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    st.sidebar.markdown("</div>", unsafe_allow_html=True)

    st.sidebar.markdown("<div class='glass-card side-section float-subtle'>", unsafe_allow_html=True)
    avatar_col, info_col = st.columns([1, 3])
    with avatar_col:
        st.markdown("<div style='width:64px;height:64px;border-radius:12px;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#ffd1e6,#eecbff);font-weight:700;'>🌺</div>", unsafe_allow_html=True)
    with info_col:
        st.markdown(f"<div style='font-weight:700'>{st.session_state.auth.get('name','Guest')}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:12px;color:#6b7280;'>{st.session_state.auth.get('email','Not signed in')}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:12px;color:#6b7280;margin-top:6px;'>Session: <b>{st.session_state.conversation_id}</b></div>", unsafe_allow_html=True)
    st.sidebar.markdown("</div>", unsafe_allow_html=True)

    st.sidebar.markdown("<div class='glass-card side-section'>", unsafe_allow_html=True)
    nav = st.sidebar.radio("Navigation", ["Chat", "Analytics", "Wellness Tips", "History", "Download Report"], index=0)
    st.sidebar.markdown("</div>", unsafe_allow_html=True)

    st.sidebar.markdown("<div class='glass-card side-section float-subtle'>", unsafe_allow_html=True)
    if st.sidebar.button("Open Secure Login"):
        open_auth_login()
    token = st.sidebar.text_input("Enter verification token", value=st.session_state.session_token, key="sidebar_token")
    if st.sidebar.button("Verify Token"):
        if not token:
            st.sidebar.warning("Paste the session token from the browser callback page.")
        else:
            try:
                st.session_state.loading = True
                data = post_session_token(token)
                st.session_state.auth.update({
                    "status": True,
                    "email": data.get("email", "").strip(),
                    "name": data.get("name", ""),
                    "streak_days": data.get("streak_days", 0),
                })
                st.session_state.session_token = token
                proactive = data.get("proactive_greeting")
                if proactive:
                    add_message("assistant", proactive)
                st.sidebar.success("Verified. Welcome!")
            except httpx.HTTPStatusError as he:
                st.sidebar.error(f"Auth failed: {he.response.text if he.response is not None else str(he)}")
            except Exception as e:
                st.sidebar.error(f"Error: {e}")
            finally:
                st.session_state.loading = False
    st.sidebar.markdown("</div>", unsafe_allow_html=True)

    st.sidebar.markdown("<div class='glass-card side-section float-subtle'>", unsafe_allow_html=True)
    st.sidebar.markdown("<div style='font-size:14px; font-weight:600; margin-bottom:6px;'>Today's Quote</div>", unsafe_allow_html=True)
    st.sidebar.markdown("<div class='quote-card'>\"Be like a lotus — let the beauty of your heart speak.\"</div>", unsafe_allow_html=True)
    st.sidebar.markdown("</div>", unsafe_allow_html=True)

    st.sidebar.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    if st.sidebar.button("Exit & Analytics"):
        if not st.session_state.auth["status"]:
            st.sidebar.warning("Please authenticate first.")
        else:
            show_exit_analytics_modal(st.session_state.auth["email"])

    if st.sidebar.button("Toggle Theme"):
        st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
        apply_theme()

    st.sidebar.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)
    st.sidebar.markdown("<div style='font-size:12px;color:#6b7280;'>AuroraMind • v1.0</div>", unsafe_allow_html=True)

# -----------------------------
# Theme application
# -----------------------------
def apply_theme():
    if st.session_state.theme == "dark":
        dark_css = """
        <style>
        .stApp { background: linear-gradient(180deg,#0f1724,#071122); color: #E6EEF8; }
        .glass-card { background: rgba(20,24,30,0.64); border: 1px solid rgba(255,255,255,0.04); color: #E6EEF8; }
        .msg-user { background: linear-gradient(120deg,#0f1220,#081229); color: #e6eef8; }
        .msg-assistant { background: linear-gradient(120deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)); color:#E6EEF8; }
        .send-btn { filter: brightness(0.95); }
        </style>
        """
        st.markdown(dark_css, unsafe_allow_html=True)
    else:
        inject_assets()

# -----------------------------
# Welcome / Hero
# -----------------------------
def render_welcome():
    st.markdown("<div style='padding:18px;'><div style='display:flex; gap:16px; align-items:center;'>", unsafe_allow_html=True)
    st.markdown(f"""
        <div style='flex:1;' class='glass-card float-subtle'>
            <div style='display:flex; align-items:center; gap:12px;'>
                <div style='font-family:{HEADER_FONT}, cursive; font-size:36px; color:#b84b8b;'>Namaste</div>
                <div style='font-size:14px; color:#6b7280;'>Good morning — welcome to your sunrise garden</div>
            </div>
            <div style='margin-top:10px; color:#5c5c5c;'>A calm, joyful space for journaling and emotional check-ins. Use the chat to reflect, or save memories with <b>Journal:</b> prefix.</div>
        </div>
        <div style='width:240px;' class='glass-card float-subtle'>
            <div style='display:flex; flex-direction:column; align-items:center; gap:6px;'>
                <lottie-player src="{LOTTIE_WELCOME}" background="transparent"  speed="1"  style="width:120px; height:120px;"  loop  autoplay></lottie-player>
                <div style='font-weight:700;'>Aurora</div>
                <div style='font-size:12px; color:#6b7280;'>Your mind wellness assistant</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    # Conversation export button (using safe download helper)
    if st.button("Export conversation (JSON)"):
        download_json_link(st.session_state.messages, "auroramind_conversation.json", "Download JSON")
    st.markdown("</div></div>", unsafe_allow_html=True)

# -----------------------------
# Main chat UI + streaming
# -----------------------------
def chat_ui():
    left_col, right_col = st.columns([3, 1])

    with left_col:
        st.markdown("<div class='glass-card float-subtle'>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; justify-content:space-between; align-items:center;'>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-family:{HEADER_FONT}, cursive; font-size:18px; font-weight:700;'>Conversation</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:12px;color:#6b7280;'>Session · {st.session_state.conversation_id}</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        messages_placeholder = st.empty()
        render_messages(messages_placeholder)

        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        with st.form("chat_form", clear_on_submit=False):
            c1, c2, c3 = st.columns([8,2,1])
            with c1:
                user_text = st.text_area("Type a message (prefix with 'Journal:' to save)", key="user_text", height=96, placeholder="Share, reflect, or write a journal entry...")
            with c2:
                mood = st.selectbox("Mood", options=["🌸 Calm","🙂 Neutral","😊 Happy","😟 Concerned","🤩 Joyful"], index=1)
            with c3:
                send = st.form_submit_button("Send")
            st.markdown("<div style='font-size:12px;color:#6b7280;'>Tip: Press the Send button or Ctrl+Enter to send.</div>", unsafe_allow_html=True)

            if send:
                if not user_text.strip():
                    st.warning("Please type something.")
                elif not st.session_state.auth["status"]:
                    st.warning("Please sign in with secure token first.")
                else:
                    add_message("user", user_text)
                    assistant_id = str(uuid.uuid4())
                    st.session_state.messages.append({"id": assistant_id, "role": "assistant", "text": "", "ts": now_iso()})
                    render_messages(messages_placeholder)
                    st.session_state.loading = True
                    try:
                        received_any = False
                        for chunk in stream_assistant_response(st.session_state.auth["email"], user_text):
                            received_any = True
                            for msg in reversed(st.session_state.messages):
                                if msg["id"] == assistant_id:
                                    msg["text"] += chunk
                                    break
                            render_messages(messages_placeholder)
                            time.sleep(0.02)
                        if not received_any:
                            with httpx.Client(timeout=30.0) as client:
                                resp = client.post(f"{BASE_URL}/assistant/stream", json={"email": st.session_state.auth["email"], "user_input": user_text})
                                if resp.status_code == 200:
                                    full = resp.text
                                else:
                                    full = f"[Backend error: {resp.status_code}]"
                            for msg in reversed(st.session_state.messages):
                                if msg["id"] == assistant_id:
                                    msg["text"] += full
                                    break
                            render_messages(messages_placeholder)
                    except httpx.HTTPStatusError as he:
                        for msg in st.session_state.messages:
                            if msg.get("id") == assistant_id:
                                msg["text"] = f"[Error from backend: {he.response.text if he.response is not None else str(he)}]"
                                break
                        render_messages(messages_placeholder)
                    except Exception as e:
                        for msg in st.session_state.messages:
                            if msg.get("id") == assistant_id:
                                msg["text"] = f"[Connection error: {e}]"
                                break
                        render_messages(messages_placeholder)
                    finally:
                        st.session_state.loading = False

    with right_col:
        st.markdown("<div class='glass-card float-subtle'>", unsafe_allow_html=True)
        st.markdown("<div style='font-weight:700;'>Quick Stats</div>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; gap:8px; margin-top:8px; flex-direction:column;'>", unsafe_allow_html=True)
        st.markdown(f"<div style='background:linear-gradient(90deg,#ffd1e6,#cdb6ff); padding:12px; border-radius:12px;'><div style='font-size:12px;color:#6b7280;'>Messages</div><div style='font-weight:700'>{len(st.session_state.messages)}</div></div>", unsafe_allow_html=True)
        st.markdown(f"<div style='background:linear-gradient(90deg,#d4fce8,#d6ffe8); padding:12px; border-radius:12px;'><div style='font-size:12px;color:#6b7280;'>Streak</div><div style='font-weight:700'>{st.session_state.auth.get('streak_days',0)} days</div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------
# Main
# -----------------------------
def main():
    if not st.session_state.theme_applied:
        apply_theme()
        st.session_state.theme_applied = True

    sidebar_ui()
    render_welcome()
    chat_ui()

    st.markdown("<div style='position:fixed; right:20px; bottom:18px;'>", unsafe_allow_html=True)
    st.markdown("<div class='glass-card' style='display:flex; gap:8px; align-items:center; padding:10px;'>", unsafe_allow_html=True)
    st.markdown("<div style='font-weight:700;'>AuroraMind</div><div style='font-size:12px;color:#6b7280;'>A peaceful sunrise garden for journaling</div>", unsafe_allow_html=True)
    st.markdown("</div></div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()