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
    {"key": "analyst",   "name": "Analyst Agent",   "icon": "🔍", "desc": "Extracts BRD intent",            "output": "extracted_context.json", "color": "#3b82f6"},
    {"key": "gap",       "name": "Gap Detector",    "icon": "🕳️", "desc": "Checks mandatory context",       "output": "gap_report.json",        "color": "#a855f7"},
    {"key": "context",   "name": "Context Loader",  "icon": "📥", "desc": "Loads pre-filled context",       "output": "context_filled.json",    "color": "#06b6d4"},
    {"key": "architect", "name": "Architect Agent", "icon": "🏗️", "desc": "Defines contracts & data model", "output": "architecture.json",      "color": "#f59e0b"},
    {"key": "pm",        "name": "PM Agent",        "icon": "📋", "desc": "Generates scoped user stories",  "output": "user_stories.json",      "color": "#ec4899"},
    {"key": "qa",        "name": "QA Agent",        "icon": "✅", "desc": "Validates stories",              "output": "qa_review.json",         "color": "#22c55e"},
]

# ----------------------------------------------------------------------
# SESSION STATE
# ----------------------------------------------------------------------
if "agent_status" not in st.session_state:
    st.session_state.agent_status = {a["key"]: "pending" for a in AGENTS}
if "pipeline_done" not in st.session_state:
    st.session_state.pipeline_done = False

# ----------------------------------------------------------------------
# STYLES
# ----------------------------------------------------------------------
st.markdown("""
<style>
    /* ---- AGENT FLOW CARDS ---- */
    .agent-card {
        position: relative;
        border-radius: 14px;
        padding: 16px 14px 14px 14px;
        margin-bottom: 14px;
        background: linear-gradient(145deg, #1a1d24, #15171d);
        border: 1px solid #2b313e;
        transition: all 0.35s ease;
        overflow: hidden;
    }
    .agent-card.pending { opacity: 0.55; }
    .agent-card.running { animation: glow 1.6s ease-in-out infinite; }
    @keyframes glow {
        0%,100% { transform: translateY(0); }
        50%     { transform: translateY(-2px); }
    }
    .agent-head { display:flex; align-items:flex-start; justify-content:space-between; gap:6px; }
    .agent-icon {
        font-size: 20px; width: 40px; height: 40px;
        display:flex; align-items:center; justify-content:center;
        border-radius: 11px; margin-right:8px; flex-shrink:0;
    }
    .agent-left { display:flex; align-items:center; }
    .agent-title { font-size: 14px; font-weight: 700; margin: 0; color:#f3f4f6; }
    .agent-desc  { font-size: 11px; color: #9ca3af; margin: 2px 0 0 0; }
    .status-badge {
        padding: 4px 11px; border-radius: 20px;
        font-size: 10px; font-weight: 800; letter-spacing:.4px;
        display:flex; align-items:center; gap:5px; white-space:nowrap; height:fit-content;
    }
    .badge-running { background: #92400e; color: #fde68a; }
    .badge-done    { background: #14532d; color: #bbf7d0; }
    .badge-pending { background: #2b313e; color: #9ca3af; }
    .track { margin-top: 12px; height: 8px; border-radius: 6px; background: #2b313e; overflow:hidden; }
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
        border:2px solid #fde68a; border-top-color:transparent;
        border-radius:50%; animation: spin 0.7s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    /* ---- BLUE→GREEN PIPELINE PROGRESS BAR ---- */
    .stProgress > div > div > div > div {
        background-image: linear-gradient(90deg,#3b82f6,#06b6d4,#22c55e) !important;
    }

    /* ---- GENERIC FANCY CARDS ---- */
    .fancy-card {
        border-radius: 14px; padding: 16px 18px; margin-bottom: 14px;
        background: linear-gradient(145deg,#1c1f27,#16181f);
        border:1px solid #2b313e;
    }
    .pill {
        display:inline-block; padding:3px 11px; border-radius:20px;
        font-size:11px; font-weight:700; margin:3px 5px 3px 0;
    }
    .section-h { font-size:13px; font-weight:700; color:#cbd5e1; margin:10px 0 6px 0; }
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
        badge = "RUNNING"
        fill = f"fill fill-running"
        fill_style = f"background:linear-gradient(90deg,{c}88,{c},#fff8,{c});"
        icon_bg = f"background:{c}33;"
        border = f"border-color:{c}; box-shadow:0 0 18px {c}55;"
    elif status == "done":
        badge = "✔ DONE"
        fill = "fill fill-done"
        fill_style = f"background:linear-gradient(90deg,{c},#4ade80);"
        icon_bg = f"background:{c}33;"
        border = f"border-color:{c}; box-shadow:0 0 14px {c}44;"
    else:
        badge = "● PENDING"
        fill = "fill fill-pending"
        fill_style = ""
        icon_bg = "background:#0f1116;"
        border = ""

    st.markdown(f"""
        
            
                
                    {agent['icon']}
                    
                        {agent['name']}
                        {agent['desc']}
                    
                
                {badge}
            
            
        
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
    
        
            
                🎫 {sid}
            
                
                    {str(priority).upper()}
                
                    📍 {points} pts
            
        
        {title}
        
            As a {as_a}
            I want {i_want}
            So that {so_that}
        
    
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
                f"{d}"
                for d in deps)
            st.markdown(badges, unsafe_allow_html=True)


# ---------- ARCHITECTURE RENDERER ----------
def render_architecture(data):
    # Integration contracts
    ic = data.get("integration_contracts", [])
    if ic:
        st.markdown("### 🔌 Integration Contracts")
        for c in ic:
            eps = "".join(f"{e}" for e in c.get("endpoints", []))
            ents = "".join(f"{e}" for e in c.get("entities", []))
            st.markdown(f"""
            
                
                    🛰️ {c.get('system','—')}
                    🔐 {c.get('auth','—')}
                
                Endpoints{eps}
                Entities{ents}
            """, unsafe_allow_html=True)

    # Data model
    dm = data.get("data_model", [])
    if dm:
        st.markdown("### 🗃️ Data Model")
        cols = st.columns(2)
        palette = ["#3b82f6", "#a855f7", "#ec4899", "#f59e0b", "#06b6d4", "#22c55e"]
        for i, ent in enumerate(dm):
            col = palette[i % len(palette)]
            fields = "".join(f"{f}" for f in ent.get("fields", []))
            rels = "".join(f"🔗 {r}" for r in ent.get("relationships", []))
            with cols[i % 2]:
                st.markdown(f"""
                
                    📦 {ent.get('entity','—')}
                    Fields{fields}
                    Relationships
                    {rels}
                """, unsafe_allow_html=True)

    # Tech dependencies
    td = data.get("technical_dependencies", [])
    if td:
        st.markdown("### 🧩 Technical Dependencies")
        chips = "".join(
            f"{t}"
            for t in td)
        st.markdown(f"{chips}", unsafe_allow_html=True)

    # Architectural notes
    notes = data.get("architectural_notes", [])
    if notes:
        st.markdown("### 📝 Architectural Notes")
        items = "".join(
            f"💡 {n}"
            for n in notes)
        st.markdown(f"{items}", unsafe_allow_html=True)


# ---------- GAP REPORT RENDERER ----------
def render_gap_report(data):
    score = data.get("completeness_score", 0)
    blocking = data.get("blocking", False)
    pct = int(float(score) * 100) if isinstance(score, (int, float)) else 0
    bar_color = "#ef4444" if pct < 40 else ("#f59e0b" if pct < 70 else "#22c55e")

    st.markdown(f"""
    
        COMPLETENESS SCORE
        {pct}%
        
            
        
        
            {'🚫 BLOCKING' if blocking else '✅ NON-BLOCKING'}
        
    """, unsafe_allow_html=True)

    status_map = {
        "missing": ("#ef4444", "#7f1d1d", "#fecaca", "❌ MISSING"),
        "partial": ("#f59e0b", "#78350f", "#fde68a", "⚠️ PARTIAL"),
        "complete": ("#22c55e", "#064e3b", "#6ee7b7", "✅ COMPLETE"),
    }
    for g in data.get("gaps", []):
        cat = g.get("category", "general").replace("_", " ").title()
        status = g.get("status", "missing")
        col, bg, fg, label = status_map.get(status, status_map["missing"])
        fields = "".join(f"{f}" for f in g.get("missing_fields", []))
        qs = "".join(f"❓ {q}" for q in g.get("questions", []))
        st.markdown(f"""
        
            
                🗂️ {cat}
                {label}
            
            Missing Fields{fields}
            Clarifying Questions
            {qs}
        """, unsafe_allow_html=True)


# ---------- CONTEXT FILLED RENDERER ----------
def render_context_filled(data):
    palette = ["#3b82f6", "#a855f7", "#ec4899", "#f59e0b", "#06b6d4", "#22c55e", "#8b5cf6"]
    for i, (cat, qa) in enumerate(data.items()):
        col = palette[i % len(palette)]
        cat_title = cat.replace("_", " ").title()
        qa_html = ""
        if isinstance(qa, dict):
            for q, a in qa.items():
                qa_html += f"""
                
                    ❓ {q}
                    💬 {a or '— not answered —'}
                """
        st.markdown(f"""
        
            📁 {cat_title}
            {qa_html}
        """, unsafe_allow_html=True)


# ---------- QA REVIEW RENDERER ----------
def render_qa_review(data):
    score = data.get("overall_quality_score", 0)
    approved = data.get("approved", False)
    sc = int(score) if isinstance(score, (int, float)) else 0
    qa_color = "#ef4444" if sc < 60 else ("#f59e0b" if sc < 80 else "#22c55e")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""
        
            QUALITY SCORE
            {sc}/100
            
                
            
        """, unsafe_allow_html=True)
    with c2:
        ac = "#22c55e" if approved else "#ef4444"
        st.markdown(f"""
        
            APPROVAL STATUS
            {'✅' if approved else '❌'}
            {'APPROVED' if approved else 'REJECTED'}
        """, unsafe_allow_html=True)

    issues = data.get("issues", [])
    if issues:
        st.markdown("### 🐞 Issues Found")
        sev_map = {
            "high": ("#ef4444", "#7f1d1d", "#fecaca"),
            "medium": ("#f59e0b", "#78350f", "#fde68a"),
            "low": ("#3b82f6", "#1e3a8a", "#bfdbfe"),
        }
        for iss in issues:
            sev = str(iss.get("severity", "low")).lower()
            col, bg, fg = sev_map.get(sev, sev_map["low"])
            st.markdown(f"""
            
                
                    🎫 {iss.get('story_id','—')}
                    {sev.upper()}
                
                {iss.get('issue','')}
            """, unsafe_allow_html=True)
    else:
        st.success("🎉 No issues found — all stories passed QA!")


# ----------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------
st.title("AI Multi-Agent BRD Automation")
st.caption("Multi-agent pipeline: Analyst → Gap Detector → Context → Architect → PM → QA")

# ----------------------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------------------
with st.sidebar:
    st.header("Pipeline Control")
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
    st.markdown("**Outputs folder:** `outputs/`")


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
    progress = progress_area.progress(0, text=" Starting pipeline... initializing agents")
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
    progress.progress(1.0, text=" Pipeline complete!")
    st.session_state.pipeline_done = True
    st.balloons()


# ======================================================================
# GENERATED ARTIFACTS (BOTTOM)
# ======================================================================
st.divider()
st.subheader("Generated Artifacts")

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

# ----- Extracted Context (raw json) -----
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

# ----- Gap Report (fancy) -----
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

# ----- Context Filled (fancy) -----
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

# ----- Architecture (fancy) -----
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

# ----- User Stories (JIRA-style) -----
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
            
                {ep_id}
                {ep_title}
                
                    🏷️ {segment}  •  {len(stories)} stories  •  {ep_points} pts
                
            """, unsafe_allow_html=True)
            cols = st.columns(2)
            for i, story in enumerate(stories):
                with cols[i % 2]:
                    render_story_card(story)

# ----- QA Review (fancy) -----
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