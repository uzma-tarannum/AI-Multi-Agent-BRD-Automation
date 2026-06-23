import streamlit as st
import json
import os
import sys
import subprocess
import time

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
st.set_page_config(page_title="BMAD: BRD → User Stories", page_icon="🤖", layout="wide")

OUTPUT_DIR = "outputs"
INPUT_DIR = "input"

AGENTS = [
    {"key": "analyst",   "name": "Analyst Agent",   "icon": "🔍", "desc": "Extracts BRD intent",            "output": "extracted_context.json", "color": "#2563eb"},
    {"key": "gap",       "name": "Gap Detector",    "icon": "🕳️", "desc": "Checks mandatory context",       "output": "gap_report.json",        "color": "#9333ea"},
    {"key": "context",   "name": "Context Loader",  "icon": "📥", "desc": "Loads pre-filled context",       "output": "context_filled.json",    "color": "#0891b2"},
    {"key": "architect", "name": "Architect Agent", "icon": "🏗️", "desc": "Defines contracts & data model", "output": "architecture.json",      "color": "#ea580c"},
    {"key": "pm",        "name": "PM Agent",        "icon": "📋", "desc": "Generates scoped user stories",  "output": "user_stories.json",      "color": "#db2777"},
    {"key": "qa",        "name": "QA Agent",        "icon": "✅", "desc": "Validates stories",              "output": "qa_review.json",         "color": "#16a34a"},
]

# ----------------------------------------------------------------------
# SESSION STATE
# ----------------------------------------------------------------------
if "agent_status" not in st.session_state:
    st.session_state.agent_status = {a["key"]: "pending" for a in AGENTS}
if "pipeline_done" not in st.session_state:
    st.session_state.pipeline_done = False

# ----------------------------------------------------------------------
# STYLES  (LIGHT BEIGE THEME + COLORFUL FONTS + PROPER CARDS)
# ----------------------------------------------------------------------
st.markdown("""
<style>
    /* ===== GLOBAL LIGHT BEIGE BACKGROUND ===== */
    .stApp {
        background: linear-gradient(135deg, #f5f0e8 0%, #faf6ef 50%, #f3ece0 100%);
    }
    [data-testid="stHeader"] { background: transparent; }
    .main .block-container { padding-top: 2rem; }

    /* ===== SIDEBAR ===== */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ede4d3 0%, #f5efe3 100%);
        border-right: 2px solid #e0d4bf;
    }
    [data-testid="stSidebar"] * { color: #5c4a32 !important; }

    /* ===== HEADINGS - COLORFUL ===== */
    h1 {
        background: linear-gradient(90deg, #2563eb, #9333ea, #db2777);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 900 !important;
        font-size: 2.4rem !important;
    }
    h2, .stSubheader {
        color: #7c3aed !important;
        font-weight: 800 !important;
    }
    h3 { color: #ea580c !important; font-weight: 700 !important; }
    .stCaption, [data-testid="stCaptionContainer"] {
        color: #8b6f47 !important; font-size: 14px !important;
    }

    /* ===== AGENT FLOW CARDS (LIGHT, PROPER, COLORFUL) ===== */
    .agent-card {
        position: relative;
        border-radius: 16px;
        padding: 18px 16px 16px 16px;
        margin-bottom: 14px;
        background: #ffffff;
        border: 2px solid #ece2d0;
        box-shadow: 0 4px 14px rgba(120, 90, 50, 0.10);
        transition: all 0.35s ease;
        overflow: hidden;
        min-height: 150px;
    }
    .agent-card.pending { opacity: 0.7; }
    .agent-card.running { animation: glow 1.6s ease-in-out infinite; }
    @keyframes glow {
        0%,100% { transform: translateY(0); }
        50%     { transform: translateY(-3px); }
    }
    .agent-head { display:flex; align-items:flex-start; justify-content:space-between; gap:6px; }
    .agent-icon {
        font-size: 22px; width: 44px; height: 44px;
        display:flex; align-items:center; justify-content:center;
        border-radius: 12px; margin-right:10px; flex-shrink:0;
    }
    .agent-left { display:flex; align-items:center; }
    .agent-title { font-size: 15px; font-weight: 800; margin: 0; }
    .agent-desc  { font-size: 11.5px; color: #8b7355; margin: 3px 0 0 0; font-weight: 500; }
    .status-badge {
        padding: 5px 12px; border-radius: 20px;
        font-size: 10px; font-weight: 800; letter-spacing:.5px;
        display:flex; align-items:center; gap:5px; white-space:nowrap; height:fit-content;
    }
    .badge-running { background: #fef3c7; color: #b45309; border: 1px solid #fcd34d; }
    .badge-done    { background: #dcfce7; color: #15803d; border: 1px solid #86efac; }
    .badge-pending { background: #f1ece1; color: #9c8868; border: 1px solid #e0d4bf; }
    .track { margin-top: 14px; height: 9px; border-radius: 6px; background: #f0e8da; overflow:hidden; }
    .fill { height: 100%; border-radius: 6px; transition: width 0.5s ease; }
    .fill-pending { width: 0%; }
    .fill-done    { width: 100%; }
    .fill-running {
        width: 100%; background-size: 200% 100%;
        animation: slide 1.2s linear infinite;
    }
    @keyframes slide { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
    .spinner {
        display:inline-block; width:9px; height:9px;
        border:2px solid #b45309; border-top-color:transparent;
        border-radius:50%; animation: spin 0.7s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    /* ===== PROGRESS BAR ===== */
    .stProgress > div > div > div > div {
        background-image: linear-gradient(90deg,#2563eb,#0891b2,#16a34a) !important;
    }

    /* ===== GENERIC FANCY CARDS (LIGHT) ===== */
    .fancy-card {
        border-radius: 16px; padding: 18px 20px; margin-bottom: 16px;
        background: #ffffff;
        border:2px solid #ece2d0;
        box-shadow: 0 4px 14px rgba(120, 90, 50, 0.08);
    }
    .pill {
        display:inline-block; padding:4px 12px; border-radius:20px;
        font-size:11px; font-weight:700; margin:3px 5px 3px 0;
    }
    .section-h { font-size:13px; font-weight:800; color:#7c3aed; margin:12px 0 6px 0; }

    /* ===== TABS - COLORFUL ===== */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px; background: #f3ece0; padding: 6px; border-radius: 14px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px; font-weight: 700; color: #8b6f47;
        background: transparent; padding: 8px 14px;
    }
    .stTabs [aria-selected="true"] {
        background: #ffffff !important; color: #7c3aed !important;
        box-shadow: 0 2px 8px rgba(120,90,50,0.12);
    }

    /* ===== METRICS ===== */
    [data-testid="stMetric"] {
        background: #ffffff; border: 2px solid #ece2d0; border-radius: 14px;
        padding: 14px 16px; box-shadow: 0 3px 10px rgba(120,90,50,0.08);
    }
    [data-testid="stMetricLabel"] { color: #8b6f47 !important; font-weight: 700 !important; }
    [data-testid="stMetricValue"] { color: #ea580c !important; font-weight: 800 !important; }

    /* ===== EXPANDERS ===== */
    [data-testid="stExpander"] {
        border: 2px solid #ece2d0 !important; border-radius: 12px !important;
        background: #fffdf9 !important;
    }

    /* ===== BUTTONS ===== */
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #2563eb, #7c3aed) !important;
        border: none !important; font-weight: 800 !important;
        border-radius: 12px !important; box-shadow: 0 4px 12px rgba(124,58,237,0.3);
    }

    /* General text on light bg */
    .stApp, .stMarkdown, p, span, label { color: #4a3c28; }
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------
def load_json(filename):
    path = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            return {"error": f"Could not parse {filename}: {e}"}
    return None


def render_agent_card(agent, status):
    c = agent["color"]
    if status == "running":
        badge = f'<span class="spinner"></span> RUNNING'
        badge_class = "badge-running"
        fill = "fill fill-running"
        fill_style = f"background:linear-gradient(90deg,{c}88,{c},#ffffffcc,{c});"
        icon_bg = f"background:{c}22;"
        border = f"border-color:{c}; box-shadow:0 0 20px {c}40;"
        title_color = c
    elif status == "done":
        badge = "✔ DONE"
        badge_class = "badge-done"
        fill = "fill fill-done"
        fill_style = f"background:linear-gradient(90deg,{c},#4ade80);"
        icon_bg = f"background:{c}22;"
        border = f"border-color:{c}66;"
        title_color = c
    else:
        badge = "● PENDING"
        badge_class = "badge-pending"
        fill = "fill fill-pending"
        fill_style = ""
        icon_bg = "background:#f3ece0;"
        border = ""
        title_color = "#9c8868"

    st.markdown(f"""
        <div class="agent-card {status}" style="{border}">
            <div class="agent-head">
                <div class="agent-left">
                    <div class="agent-icon" style="{icon_bg}">{agent['icon']}</div>
                    <div>
                        <p class="agent-title" style="color:{title_color};">{agent['name']}</p>
                        <p class="agent-desc">{agent['desc']}</p>
                    </div>
                </div>
                <div class="status-badge {badge_class}">{badge}</div>
            </div>
            <div class="track"><div class="{fill}" style="{fill_style}"></div></div>
        </div>
    """, unsafe_allow_html=True)


def priority_color(priority):
    return {
        "high": "#ef4444", "critical": "#dc2626",
        "medium": "#f59e0b", "low": "#22c55e",
    }.get(str(priority).lower(), "#6b7280")


# ---------- COLORFUL STORY CARD ----------
def render_story_card(story):
    sid       = story.get("story_id", "US-??")
    title     = story.get("title", "Untitled")
    as_a      = story.get("as_a", "")
    i_want    = story.get("i_want", "")
    so_that   = story.get("so_that", "")
    priority  = story.get("priority", "Medium")
    points    = story.get("story_points", "—")
    accept    = story.get("acceptance_criteria", [])
    deps      = story.get("dependencies", [])
    in_scope  = story.get("in_scope", [])
    out_scope = story.get("out_of_scope", [])
    pc        = priority_color(priority)

    st.markdown(f"""
    <div class="fancy-card" style="border-left:6px solid {pc};">
        <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
            <span style="font-size:13px; font-weight:800; color:#2563eb;">🎫 {sid}</span>
            <div>
                <span class="pill" style="background:{pc}22; color:{pc};">{str(priority).upper()}</span>
                <span class="pill" style="background:#7c3aed22; color:#7c3aed;">📍 {points} pts</span>
            </div>
        </div>
        <div style="font-size:15px; font-weight:800; color:#4a3c28; margin:10px 0;">{title}</div>
        <div style="font-size:13px; line-height:1.7;">
            <div><b style="color:#2563eb;">As a</b> {as_a}</div>
            <div><b style="color:#db2777;">I want</b> {i_want}</div>
            <div><b style="color:#16a34a;">So that</b> {so_that}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander(f"📖 Details — {sid}"):
        if accept:
            st.markdown("**✅ Acceptance Criteria**")
            for ac in accept:
                st.markdown(f"- {ac}")
        cols = st.columns(2)
        with cols[0]:
            if in_scope:
                st.markdown("**🟢 In Scope**")
                for item in in_scope:
                    st.markdown(f"- {item}")
        with cols[1]:
            if out_scope:
                st.markdown("**🔴 Out of Scope**")
                for item in out_scope:
                    st.markdown(f"- {item}")
        if deps:
            st.markdown("**🔗 Dependencies**")
            badges = " ".join(
                f'<span class="pill" style="background:#0891b222; color:#0891b2;">{d}</span>'
                for d in deps)
            st.markdown(badges, unsafe_allow_html=True)


# ---------- ARCHITECTURE RENDERER ----------
def render_architecture(data):
    ic = data.get("integration_contracts", [])
    if ic:
        st.markdown("### 🔌 Integration Contracts")
        for c in ic:
            eps = "".join(f'<span class="pill" style="background:#2563eb22;color:#2563eb;">{e}</span>' for e in c.get("endpoints", []))
            ents = "".join(f'<span class="pill" style="background:#16a34a22;color:#16a34a;">{e}</span>' for e in c.get("entities", []))
            st.markdown(f"""
            <div class="fancy-card">
                <div style="display:flex; justify-content:space-between; flex-wrap:wrap;">
                    <span style="font-weight:800; color:#ea580c;">🛰️ {c.get('system','—')}</span>
                    <span class="pill" style="background:#9333ea22;color:#9333ea;">🔐 {c.get('auth','—')}</span>
                </div>
                <div class="section-h">Endpoints</div>{eps}
                <div class="section-h">Entities</div>{ents}
            </div>""", unsafe_allow_html=True)

    dm = data.get("data_model", [])
    if dm:
        st.markdown("### 🗃️ Data Model")
        cols = st.columns(2)
        palette = ["#2563eb", "#9333ea", "#db2777", "#ea580c", "#0891b2", "#16a34a"]
        for i, ent in enumerate(dm):
            col = palette[i % len(palette)]
            fields = "".join(f'<span class="pill" style="background:{col}18;color:{col};">{f}</span>' for f in ent.get("fields", []))
            rels = "".join(f'<span class="pill" style="background:#8b735518;color:#8b6f47;">🔗 {r}</span>' for r in ent.get("relationships", []))
            with cols[i % 2]:
                st.markdown(f"""
                <div class="fancy-card" style="border-top:4px solid {col};">
                    <span style="font-weight:800; color:{col};">📦 {ent.get('entity','—')}</span>
                    <div class="section-h">Fields</div>{fields}
                    <div class="section-h">Relationships</div>{rels}
                </div>""", unsafe_allow_html=True)

    td = data.get("technical_dependencies", [])
    if td:
        st.markdown("### 🧩 Technical Dependencies")
        chips = "".join(f'<span class="pill" style="background:#0891b222;color:#0891b2;">{t}</span>' for t in td)
        st.markdown(f'<div class="fancy-card">{chips}</div>', unsafe_allow_html=True)

    notes = data.get("architectural_notes", [])
    if notes:
        st.markdown("### 📝 Architectural Notes")
        items = "".join(f'<div style="margin:6px 0;color:#4a3c28;">💡 {n}</div>' for n in notes)
        st.markdown(f'<div class="fancy-card">{items}</div>', unsafe_allow_html=True)


# ---------- GAP REPORT RENDERER ----------
def render_gap_report(data):
    score = data.get("completeness_score", 0)
    blocking = data.get("blocking", False)
    pct = int(float(score) * 100) if isinstance(score, (int, float)) else 0
    bar_color = "#ef4444" if pct < 40 else ("#f59e0b" if pct < 70 else "#22c55e")

    st.markdown(f"""
    <div class="fancy-card" style="text-align:center;">
        <div style="font-size:12px; font-weight:800; color:#8b6f47; letter-spacing:1px;">COMPLETENESS SCORE</div>
        <div style="font-size:40px; font-weight:900; color:{bar_color};">{pct}%</div>
        <div style="height:12px; border-radius:8px; background:#f0e8da; overflow:hidden; margin:10px 0;">
            <div style="width:{pct}%; height:100%; background:{bar_color}; border-radius:8px;"></div>
        </div>
        <span class="pill" style="background:{'#ef444422' if blocking else '#22c55e22'}; color:{'#dc2626' if blocking else '#16a34a'};">
            {'🚫 BLOCKING' if blocking else '✅ NON-BLOCKING'}
        </span>
    </div>""", unsafe_allow_html=True)

    status_map = {
        "missing": ("#ef4444", "❌ MISSING"),
        "partial": ("#f59e0b", "⚠️ PARTIAL"),
        "complete": ("#22c55e", "✅ COMPLETE"),
    }
    for g in data.get("gaps", []):
        cat = g.get("category", "general").replace("_", " ").title()
        status = g.get("status", "missing")
        col, label = status_map.get(status, status_map["missing"])
        fields = "".join(f'<span class="pill" style="background:{col}18;color:{col};">{f}</span>' for f in g.get("missing_fields", []))
        qs = "".join(f'<div style="margin:5px 0;color:#4a3c28;">❓ {q}</div>' for q in g.get("questions", []))
        st.markdown(f"""
        <div class="fancy-card" style="border-left:6px solid {col};">
            <div style="display:flex; justify-content:space-between; flex-wrap:wrap;">
                <span style="font-weight:800; color:#4a3c28;">🗂️ {cat}</span>
                <span class="pill" style="background:{col}22;color:{col};">{label}</span>
            </div>
            <div class="section-h">Missing Fields</div>{fields}
            <div class="section-h">Clarifying Questions</div>{qs}
        </div>""", unsafe_allow_html=True)


# ---------- CONTEXT FILLED RENDERER ----------
def render_context_filled(data):
    palette = ["#2563eb", "#9333ea", "#db2777", "#ea580c", "#0891b2", "#16a34a", "#8b5cf6"]
    for i, (cat, qa) in enumerate(data.items()):
        col = palette[i % len(palette)]
        cat_title = cat.replace("_", " ").title()
        qa_html = ""
        if isinstance(qa, dict):
            for q, a in qa.items():
                qa_html += f"""
                <div style="margin:8px 0; padding:8px 12px; background:{col}10; border-radius:10px;">
                    <div style="font-weight:700; color:{col};">❓ {q}</div>
                    <div style="color:#4a3c28; margin-top:4px;">💬 {a or '— not answered —'}</div>
                </div>"""
        st.markdown(f"""
        <div class="fancy-card" style="border-top:4px solid {col};">
            <div style="font-weight:800; color:{col}; font-size:15px;">📁 {cat_title}</div>
            {qa_html}
        </div>""", unsafe_allow_html=True)


# ---------- QA REVIEW RENDERER ----------
def render_qa_review(data):
    score = data.get("overall_quality_score", 0)
    approved = data.get("approved", False)
    sc = int(score) if isinstance(score, (int, float)) else 0
    qa_color = "#ef4444" if sc < 60 else ("#f59e0b" if sc < 80 else "#22c55e")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""
        <div class="fancy-card" style="text-align:center;">
            <div style="font-size:12px; font-weight:800; color:#8b6f47; letter-spacing:1px;">QUALITY SCORE</div>
            <div style="font-size:38px; font-weight:900; color:{qa_color};">{sc}/100</div>
            <div style="height:12px; border-radius:8px; background:#f0e8da; overflow:hidden; margin-top:8px;">
                <div style="width:{sc}%; height:100%; background:{qa_color}; border-radius:8px;"></div>
            </div>
        </div>""", unsafe_allow_html=True)
    with c2:
        ac = "#22c55e" if approved else "#ef4444"
        st.markdown(f"""
        <div class="fancy-card" style="text-align:center;">
            <div style="font-size:12px; font-weight:800; color:#8b6f47; letter-spacing:1px;">APPROVAL STATUS</div>
            <div style="font-size:38px;">{'✅' if approved else '❌'}</div>
            <div style="font-weight:900; color:{ac};">{'APPROVED' if approved else 'REJECTED'}</div>
        </div>""", unsafe_allow_html=True)

    issues = data.get("issues", [])
    if issues:
        st.markdown("### 🐞 Issues Found")
        sev_map = {
            "high": "#ef4444",
            "medium": "#f59e0b",
            "low": "#3b82f6",
        }
        for iss in issues:
            sev = str(iss.get("severity", "low")).lower()
            col = sev_map.get(sev, sev_map["low"])
            st.markdown(f"""
            <div class="fancy-card" style="border-left:6px solid {col};">
                <div style="display:flex; justify-content:space-between;">
                    <span style="font-weight:800; color:#2563eb;">🎫 {iss.get('story_id','—')}</span>
                    <span class="pill" style="background:{col}22;color:{col};">{sev.upper()}</span>
                </div>
                <div style="color:#4a3c28; margin-top:6px;">{iss.get('issue','')}</div>
            </div>""", unsafe_allow_html=True)
    else:
        st.success("🎉 No issues found — all stories passed QA!")


# ----------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------
st.title("🤖 AI Multi-Agent BRD Automation")
st.caption("Multi-agent pipeline: Analyst → Gap Detector → Context → Architect → PM → QA")

# ----------------------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Pipeline Control")
    os.makedirs(INPUT_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    existing_brds = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith((".pdf", ".txt", ".docx"))]

    uploaded = st.file_uploader("Upload BRD document", type=["pdf", "txt", "docx"])
    if uploaded:
        save_path = os.path.join(INPUT_DIR, uploaded.name)
        with open(save_path, "wb") as f:
            f.write(uploaded.getbuffer())
        st.success(f"Saved {uploaded.name}")
        existing_brds = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith((".pdf", ".txt", ".docx"))]

    selected_brd = st.selectbox("Select BRD file", existing_brds) if existing_brds else None
    run_clicked = st.button("🚀 Run Pipeline", type="primary",
                            use_container_width=True, disabled=not selected_brd)
    st.divider()
    st.markdown("**📁 Outputs folder:** `outputs/`")


# ======================================================================
# AGENTIC FLOW (TOP)
# ======================================================================
st.subheader("🔄 Agentic Flow")
flow_cols = st.columns(len(AGENTS))
flow_placeholders = {}
for col, a in zip(flow_cols, AGENTS):
    with col:
        flow_placeholders[a["key"]] = st.empty()

def paint_flow():
    for a in AGENTS:
        with flow_placeholders[a["key"]]:
            render_agent_card(a, st.session_state.agent_status[a["key"]])

paint_flow()
progress_area = st.empty()


# ======================================================================
# RUN PIPELINE
# ======================================================================
if run_clicked and selected_brd:
    st.session_state.pipeline_done = False
    st.session_state.agent_status = {a["key"]: "pending" for a in AGENTS}
    st.session_state.agent_status[AGENTS[0]["key"]] = "running"
    paint_flow()

    brd_path = os.path.join(INPUT_DIR, selected_brd)
    progress = progress_area.progress(0, text="🚀 Starting pipeline... initializing agents")
    time.sleep(0.4)

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    proc = subprocess.Popen(
        [sys.executable, "main.py", brd_path, "--auto"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1, encoding="utf-8", errors="replace", env=env,
    )

    completed_order = []
    for line in proc.stdout:
        for i, a in enumerate(AGENTS):
            if a["output"] in line and a["key"] not in completed_order:
                completed_order.append(a["key"])
                st.session_state.agent_status[a["key"]] = "done"
                if i + 1 < len(AGENTS):
                    nxt = AGENTS[i + 1]["key"]
                    if st.session_state.agent_status[nxt] == "pending":
                        st.session_state.agent_status[nxt] = "running"
                paint_flow()
                progress.progress(len(completed_order) / len(AGENTS),
                                  text=f"⚙️ {len(completed_order)}/{len(AGENTS)} agents completed")

    proc.wait()
    for a in AGENTS:
        st.session_state.agent_status[a["key"]] = "done" if load_json(a["output"]) else "pending"
    paint_flow()
    progress.progress(1.0, text="✅ Pipeline complete!")
    st.session_state.pipeline_done = True
    st.balloons()


# ======================================================================
# GENERATED ARTIFACTS (BOTTOM)
# ======================================================================
st.divider()
st.subheader("📦 Generated Artifacts")

tabs = st.tabs([
    "📊 Summary", "🔍 Extracted Context", "🕳️ Gap Report",
    "📥 Context Filled", "🏗️ Architecture", "📋 User Stories", "✅ QA Review",
])

# ----- Summary -----
with tabs[0]:
    gap = load_json("gap_report.json")
    qa = load_json("qa_review.json")
    stories_data = load_json("user_stories.json")
    if not (gap or qa or stories_data):
        st.info("No artifacts yet. Upload a BRD and click **Run Pipeline**.")
    else:
        c1, c2, c3 = st.columns(3)
        if gap and isinstance(gap, dict):
            comp = gap.get("completeness", gap.get("completeness_score", "—"))
            c1.metric("Completeness", comp)
        if qa and isinstance(qa, dict):
            c2.metric("QA Quality", qa.get("overall_quality_score", qa.get("quality", "—")))
            approved = qa.get("approved", None)
            c3.metric("Approved", "✅ Yes" if approved else ("❌ No" if approved is not None else "—"))
        if stories_data and isinstance(stories_data, dict):
            epics = stories_data.get("epics", [])
            total = sum(len(ep.get("user_stories", [])) for ep in epics)
            total_points = sum(s.get("story_points", 0) for ep in epics
                               for s in ep.get("user_stories", [])
                               if isinstance(s.get("story_points"), (int, float)))
            cc1, cc2, cc3 = st.columns(3)
            cc1.metric("📚 Epics", len(epics))
            cc2.metric("🎫 User Stories", total)
            cc3.metric("📍 Total Story Points", total_points)

# ----- Extracted Context -----
with tabs[1]:
    data = load_json("extracted_context.json")
    if data is None:
        st.info("`extracted_context.json` not generated yet.")
    else:
        st.download_button("⬇️ Download extracted_context.json",
                           data=json.dumps(data, indent=2),
                           file_name="extracted_context.json", mime="application/json",
                           key="dl_extracted")
        st.json(data)

# ----- Gap Report -----
with tabs[2]:
    data = load_json("gap_report.json")
    if data is None:
        st.info("`gap_report.json` not generated yet.")
    else:
        st.download_button("⬇️ Download gap_report.json",
                           data=json.dumps(data, indent=2),
                           file_name="gap_report.json", mime="application/json",
                           key="dl_gap")
        render_gap_report(data)

# ----- Context Filled -----
with tabs[3]:
    data = load_json("context_filled.json")
    if data is None:
        st.info("`context_filled.json` not generated yet.")
    elif not data:
        st.success("✅ No gaps needed filling — context was complete!")
    else:
        st.download_button("⬇️ Download context_filled.json",
                           data=json.dumps(data, indent=2),
                           file_name="context_filled.json", mime="application/json",
                           key="dl_ctx")
        render_context_filled(data)

# ----- Architecture -----
with tabs[4]:
    data = load_json("architecture.json")
    if data is None:
        st.info("`architecture.json` not generated yet.")
    else:
        st.download_button("⬇️ Download architecture.json",
                           data=json.dumps(data, indent=2),
                           file_name="architecture.json", mime="application/json",
                           key="dl_arch")
        render_architecture(data)

# ----- User Stories -----
with tabs[5]:
    data = load_json("user_stories.json")
    if data is None:
        st.info("`user_stories.json` not generated yet.")
    else:
        epics = data.get("epics", []) if isinstance(data, dict) else []
        all_stories = [s for ep in epics for s in ep.get("user_stories", [])]
        total_points = sum(s.get("story_points", 0) for s in all_stories
                           if isinstance(s.get("story_points"), (int, float)))
        m1, m2, m3 = st.columns(3)
        m1.metric("📚 Epics", len(epics))
        m2.metric("🎫 User Stories", len(all_stories))
        m3.metric("📍 Total Story Points", total_points)
        st.download_button("⬇️ Download user_stories.json",
                           data=json.dumps(data, indent=2),
                           file_name="user_stories.json", mime="application/json",
                           key="dl_stories")
        priorities = sorted({str(s.get("priority", "Medium")) for s in all_stories})
        chosen = st.multiselect("Filter by priority", priorities, default=priorities)
        st.divider()
        for ep in epics:
            ep_id    = ep.get("epic_id", "EP-??")
            ep_title = ep.get("title", "")
            segment  = ep.get("segment", "")
            stories  = [s for s in ep.get("user_stories", [])
                        if str(s.get("priority", "Medium")) in chosen]
            if not stories:
                continue
            ep_points = sum(s.get("story_points", 0) for s in stories
                            if isinstance(s.get("story_points"), (int, float)))
            st.markdown(f"""
            <div class="fancy-card" style="background:linear-gradient(135deg,#2563eb12,#9333ea12); border-left:6px solid #7c3aed;">
                <span class="pill" style="background:#7c3aed22;color:#7c3aed;">{ep_id}</span>
                <span style="font-size:17px; font-weight:800; color:#4a3c28;">{ep_title}</span>
                <div style="font-size:12px; color:#8b6f47; margin-top:6px;">
                    🏷️ {segment} &nbsp;•&nbsp; {len(stories)} stories &nbsp;•&nbsp; {ep_points} pts
                </div>
            </div>""", unsafe_allow_html=True)
            cols = st.columns(2)
            for i, story in enumerate(stories):
                with cols[i % 2]:
                    render_story_card(story)

# ----- QA Review -----
with tabs[6]:
    data = load_json("qa_review.json")
    if data is None:
        st.info("`qa_review.json` not generated yet.")
    else:
        st.download_button("⬇️ Download qa_review.json",
                           data=json.dumps(data, indent=2),
                           file_name="qa_review.json", mime="application/json",
                           key="dl_qa")
        render_qa_review(data)
