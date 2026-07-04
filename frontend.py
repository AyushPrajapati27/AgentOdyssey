import os
import streamlit as st
from datetime import datetime
from langchain_core.messages import HumanMessage
from main import app

st.set_page_config(
    page_title="AgentOdyssey — Beach & Flight Planner",
    page_icon="🏖️",
    layout="wide"
)

# ────────────────────────────────────────────────────────────────────────────
# NO-HALLUCINATION GUARD
# If an agent returns nothing useful, show an honest "not found" message
# instead of letting empty/garbage text pass through to the user.
# ────────────────────────────────────────────────────────────────────────────
_NO_DATA_MARKERS = [
    "no flight", "no hotel", "not found", "n/a", "no data available",
    "unable to find", "couldn't find", "could not find", "no results",
    "no itinerary", "no information", "nothing found", "no options",
]

def is_missing(text: str) -> bool:
    if not text or not text.strip():
        return True
    t = text.strip().lower()
    if len(t) < 15:
        return True
    return any(marker in t for marker in _NO_DATA_MARKERS)

FALLBACK_MESSAGES = {
    "flight_agent": "🛫 Sorry, we couldn't find any flights for this route. Try adjusting your dates or cities.",
    "hotel_agent": "🏨 Sorry, we couldn't find any hotels for this destination. Try adjusting your dates or budget.",
    "itinerary_agent": "🗺️ Sorry, we couldn't put together an itinerary from the available data.",
    "final_agent": "🧾 Sorry, we couldn't generate a complete travel plan. Please refine your query and try again.",
}

def render_agent_body(node_name: str, text: str):
    if is_missing(text):
        st.markdown(
            f"<div class='empty-wave'>{FALLBACK_MESSAGES.get(node_name, 'Sorry, no data was returned.')}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(f"<div class='agent-copy'>{text}</div>", unsafe_allow_html=True)


# ────────────────────────────────────────────────────────────────────────────
# STYLE — Beach & Flights: ocean-gradient hero, wave divider, sandy paper
# cards, coral/sunset accents, boarding-pass stubs.
# ────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Nunito:wght@400;500;600;700;800&family=Space+Mono:wght@400;700&display=swap');

:root {
    --ocean-deep: #0a6e78;
    --ocean-mid: #1a93a0;
    --ocean-light: #6fd7d4;
    --sand: #fdf6e6;
    --sand-dark: #f2e2b8;
    --coral: #ff6f59;
    --sunset: #ffb03f;
    --ink: #103a44;
    --ink-soft: #4d7480;
    --text-muted: #7fa6ac;
}

html, body, .stApp {
    font-family: 'Nunito', sans-serif;
    background: var(--sand);
}

/* ── Hero: ocean gradient with wave divider ── */
.hero-wrapper {
    position: relative;
    overflow: hidden;
    margin: -1rem -1rem 0;
    height: 340px;
}
.hero-bg {
    width: 100%; height: 100%;
    object-fit: cover;
    display: block;
    filter: brightness(0.75) saturate(1.15);
    position: absolute; top: 0; left: 0;
}
.hero-tint {
    position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(10,110,120,0.35) 0%, rgba(10,58,68,0.55) 100%);
}
.hero-content {
    position: relative; z-index: 2;
    height: 100%;
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    text-align: center; padding: 2rem;
}
.hero-badge {
    background: rgba(255,255,255,0.18);
    border: 1px solid rgba(255,255,255,0.5);
    backdrop-filter: blur(4px);
    color: #fff !important;
    font-family: 'Space Mono', monospace;
    font-size: 0.72rem; font-weight: 700;
    letter-spacing: 0.16em; text-transform: uppercase;
    padding: 0.35rem 1rem; border-radius: 20px;
    margin-bottom: 1rem;
}
.hero-title {
    font-family: 'Fredoka', sans-serif;
    font-size: 3.1rem; font-weight: 700;
    color: #ffffff;
    margin: 0 0 0.5rem;
    text-shadow: 0 3px 18px rgba(0,0,0,0.25);
}
.hero-title .accent { color: var(--sunset); }
.hero-sub {
    color: #eaf7f6;
    font-size: 1.02rem; max-width: 580px; line-height: 1.6;
}
.hero-plane {
    position: absolute; top: 26px; right: 5%; z-index: 3;
    font-size: 2rem;
    animation: fly 6s ease-in-out infinite;
}
@keyframes fly {
    0%, 100% { transform: translate(0, 0) rotate(6deg); }
    50% { transform: translate(-14px, -10px) rotate(6deg); }
}
.wave-divider {
    position: absolute; bottom: -2px; left: 0; width: 100%; z-index: 4; line-height: 0;
}

/* ── Destination beach cards ── */
.dest-card {
    border-radius: 14px; overflow: hidden; position: relative;
    height: 96px; cursor: pointer;
    border: 2px solid var(--sand);
    box-shadow: 0 6px 16px rgba(10,58,68,0.12);
}
.dest-card img { width: 100%; height: 100%; object-fit: cover; filter: brightness(0.65) saturate(1.1); }
.dest-label {
    position: absolute; bottom: 8px; left: 0; right: 0; text-align: center;
    color: #fff; font-size: 0.82rem; font-weight: 800;
    font-family: 'Nunito', sans-serif; text-shadow: 0 1px 5px rgba(0,0,0,0.55);
}

/* ── Boarding pass input card ── */
.ticket-card {
    position: relative;
    background: #ffffff;
    border-radius: 16px;
    padding: 1.6rem 1.9rem;
    margin: 1.6rem 0 1rem;
    box-shadow: 0 14px 30px rgba(10,58,68,0.14);
    border: 1.5px dashed var(--ocean-mid);
}
.ticket-card::before, .ticket-card::after {
    content: ''; position: absolute; width: 22px; height: 22px;
    background: var(--sand); border-radius: 50%; top: 50%; transform: translateY(-50%);
}
.ticket-card::before { left: -11px; }
.ticket-card::after { right: -11px; }
.ticket-label {
    font-family: 'Space Mono', monospace;
    color: var(--ocean-deep);
    font-size: 0.74rem; font-weight: 700;
    letter-spacing: 0.12em; text-transform: uppercase;
    margin-bottom: 0.6rem;
}
.ticket-label .icon { color: var(--coral); }

/* ── Quick-pick chips ── */
div[data-testid="column"] div[data-testid="stButton"] > button {
    background: rgba(111,215,212,0.18) !important;
    color: var(--ocean-deep) !important;
    border: 1.5px dashed var(--ocean-mid) !important;
    border-radius: 20px !important;
    font-weight: 700 !important;
    box-shadow: none !important;
    padding: 0.4rem 1rem !important;
    font-size: 0.85rem !important;
}
div[data-testid="column"] div[data-testid="stButton"] > button:hover {
    background: rgba(111,215,212,0.32) !important;
    transform: none !important;
}

/* ── Generate button — sunset gradient ── */
div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #ffb03f 0%, #ff6f59 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 14px !important;
    padding: 0.9rem 2.5rem !important;
    font-size: 1.08rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.02em !important;
    width: 100% !important;
    box-shadow: 0 10px 26px rgba(255,111,89,0.35) !important;
    transition: all 0.25s ease !important;
}
div[data-testid="stButton"] > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 14px 32px rgba(255,111,89,0.5) !important;
}

/* ── Section headers ── */
.sec-head {
    display: flex; align-items: center; gap: 0.7rem;
    margin: 2.2rem 0 0.9rem;
    padding-bottom: 0.55rem;
    border-bottom: 2px dotted var(--sand-dark);
}
.sec-head .sun-badge {
    font-family: 'Space Mono', monospace;
    color: #fff; background: var(--ocean-mid);
    border-radius: 50%; width: 28px; height: 28px;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.8rem; font-weight: 700; flex-shrink: 0;
}
.sec-head span.title { font-family: 'Fredoka', sans-serif; font-size: 1.35rem; font-weight: 600; color: var(--ink); }

/* ── Agent status widgets ── */
[data-testid="stStatusWidget"] {
    background: #ffffff !important;
    border: 1.5px solid var(--sand-dark) !important;
    border-radius: 14px !important;
}
[data-testid="stStatusWidget"] > div:first-child { background: #fffaf0 !important; border-radius: 14px 14px 0 0 !important; }
[data-testid="stStatusWidget"] details,
[data-testid="stStatusWidget"] details > div,
[data-testid="stStatusWidget"] [data-testid="stVerticalBlock"] {
    background: #ffffff !important; color: var(--ink) !important; padding: 0.3rem 0.6rem !important;
}
[data-testid="stStatusWidget"] * { color: var(--ink) !important; }
[data-testid="stStatusWidget"] a { color: var(--ocean-deep) !important; }
[data-testid="stStatusWidget"] hr { border-color: var(--sand-dark) !important; }
[data-testid="stStatusWidget"] label p { color: var(--ink) !important; font-weight: 700 !important; }

.agent-copy { color: var(--ink); line-height: 1.75; font-size: 0.95rem; }
.empty-wave {
    border: 2px dashed var(--coral);
    background: rgba(255,111,89,0.08);
    color: #b5432f;
    border-radius: 12px;
    padding: 0.85rem 1.1rem;
    font-size: 0.9rem;
    font-style: italic;
}

/* ── Metric strip ── */
.metric-strip {
    display: flex; background: #ffffff; border-radius: 16px;
    margin: 1.6rem 0; box-shadow: 0 10px 26px rgba(10,58,68,0.1); overflow: hidden;
    border: 1.5px solid var(--sand-dark);
}
.metric-stub {
    flex: 1; text-align: center; padding: 1.15rem 0.8rem;
    border-right: 2px dotted var(--sand-dark);
}
.metric-stub:last-child { border-right: none; }
.metric-val { font-family: 'Fredoka', sans-serif; font-size: 2rem; font-weight: 700; color: var(--coral); }
.metric-lbl { font-family: 'Space Mono', monospace; font-size: 0.68rem; color: var(--ink-soft); margin-top: 0.25rem; text-transform: uppercase; letter-spacing: 0.1em; }

/* ── Final plan — beach postcard ── */
.postcard {
    position: relative;
    background: #ffffff;
    border-radius: 16px;
    padding: 2rem 2.2rem;
    line-height: 1.85;
    color: var(--ink);
    font-size: 0.97rem;
    box-shadow: 0 16px 36px rgba(10,58,68,0.14);
    border-top: 6px solid var(--ocean-mid);
}
.postcard::before {
    content: '✦ WISH YOU WERE HERE ✦';
    position: absolute; top: -14px; right: 22px;
    font-family: 'Space Mono', monospace;
    font-size: 0.62rem; letter-spacing: 0.1em;
    color: #fff; background: var(--coral);
    border-radius: 20px;
    padding: 4px 12px;
}
.postcard p, .postcard li { color: var(--ink) !important; }

/* ── Save / luggage tag bar ── */
.tag-bar {
    background: #fff;
    border: 1.5px dashed var(--ocean-mid);
    border-radius: 12px;
    padding: 0.9rem 1.2rem;
    color: var(--ink-soft);
    font-size: 0.88rem;
    margin-top: 0.6rem;
}
.tag-bar code { color: var(--ocean-deep); background: var(--sand); }

/* ── Sidebar: departure board ── */
section[data-testid="stSidebar"] { background: var(--ocean-deep) !important; border-right: none !important; }
.sidebar-brand {
    font-family: 'Fredoka', sans-serif;
    color: #fff; font-size: 1.4rem; font-weight: 700;
    margin: 0.4rem 0 0.1rem;
}
.sidebar-brand .accent { color: var(--sunset); }
.sidebar-tagline { font-family: 'Space Mono', monospace; color: rgba(255,255,255,0.7); font-size: 0.7rem; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 0.8rem; }
.sidebar-title { color: var(--sunset); font-size: 0.82rem; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; margin: 1.2rem 0 0.5rem; }
.sidebar-chip {
    background: rgba(255,255,255,0.08);
    border-radius: 8px; padding: 0.5rem 0.8rem; margin-bottom: 0.4rem;
    font-size: 0.83rem; color: #eaf7f6;
}
.sidebar-stop {
    display: flex; align-items: center; gap: 0.5rem;
    background: rgba(255,255,255,0.06);
    border-left: 3px solid var(--sunset);
    border-radius: 6px; padding: 0.45rem 0.7rem; margin-bottom: 0.4rem;
    font-size: 0.82rem; color: #eaf7f6;
}

#MainMenu, footer, header { visibility: hidden; }

.stTextArea textarea {
    background: #ffffff !important;
    border: 1.5px solid var(--sand-dark) !important;
    border-radius: 12px !important;
    color: var(--ink) !important;
    font-size: 0.95rem !important; resize: none !important;
}
.stTextArea textarea:focus { border-color: var(--ocean-mid) !important; box-shadow: 0 0 0 2px rgba(26,147,160,0.2) !important; }
.stTextArea textarea::placeholder { color: #9db8ba !important; }

input[type="text"], .stTextInput input {
    background: rgba(255,255,255,0.1) !important;
    border: 1px solid rgba(255,255,255,0.25) !important;
    border-radius: 8px !important;
    color: #fff !important;
}
input[type="text"]:focus, .stTextInput input:focus { border-color: var(--sunset) !important; box-shadow: 0 0 0 2px rgba(255,176,63,0.25) !important; }
input[type="text"]::placeholder { color: rgba(255,255,255,0.5) !important; }

.stTextInput label, .stTextArea label, .stSelectbox label, .stNumberInput label {
    color: var(--ocean-deep) !important; font-size: 0.78rem !important; font-weight: 800 !important; letter-spacing: 0.06em !important;
}
section[data-testid="stSidebar"] .stTextInput label { color: var(--sunset) !important; }

.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 { color: var(--ink) !important; font-family: 'Fredoka', sans-serif; }
.stMarkdown code { background: var(--sand) !important; color: var(--ocean-deep) !important; padding: 0.15em 0.4em; border-radius: 4px; }

.stAlert { background: #fff8ea !important; border-radius: 12px !important; border: 1.5px solid var(--sunset) !important; }
.stAlert p, .stAlert div { color: var(--ink) !important; }

section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] .stMarkdown { color: #eaf7f6 !important; }
section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.15) !important; }

div[data-testid="stDownloadButton"] > button {
    background: rgba(26,147,160,0.12) !important;
    color: var(--ocean-deep) !important;
    border: 1.5px solid var(--ocean-mid) !important;
    border-radius: 12px !important;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("<div class='sidebar-brand'>Agent<span class='accent'>Odyssey</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='sidebar-tagline'>🌴 Sun, sand & smart planning 🌴</div>", unsafe_allow_html=True)
    st.markdown("---")

    thread_id = st.text_input("👤 Traveller ID", value="ayush27",
                              help="Your session ID — keeps travel history across queries")

    st.markdown("<div class='sidebar-title'>Powered By</div>", unsafe_allow_html=True)
    for tech in ["🔗 LangGraph", "🧠 Groq · LLaMA 3.3 70B", "🐘 PostgreSQL", "🔍 Tavily Search", "✈️ AviationStack"]:
        st.markdown(f"<div class='sidebar-chip'>{tech}</div>", unsafe_allow_html=True)

    st.markdown("<div class='sidebar-title'>Flight Path</div>", unsafe_allow_html=True)
    for step in ["① Flight Agent", "② Hotel Agent", "③ Itinerary Agent", "④ Final Agent"]:
        st.markdown(f"<div class='sidebar-stop'>{step}</div>", unsafe_allow_html=True)

# ── Hero with wave divider ────────────────────────────────────────────────────
st.markdown("""
<div class="hero-wrapper">
    <img class="hero-bg"
         src="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1400&q=80"
         alt="tropical beach"/>
    <div class="hero-tint"></div>
    <div class="hero-plane">✈️</div>
    <div class="hero-content">
        <div class="hero-badge">🌊 Multi-Agent Beach Getaway Desk</div>
        <div class="hero-title">Agent<span class="accent">Odyssey</span></div>
        <div class="hero-sub">Four agents chart your course — Flights, Hotels, Itinerary and the Final Plan — so all you have to pack is sunscreen.</div>
    </div>
    <svg class="wave-divider" viewBox="0 0 1440 90" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" style="width:100%;height:70px;">
        <path fill="#fdf6e6" d="M0,32 C240,90 480,0 720,28 C960,56 1200,88 1440,40 L1440,90 L0,90 Z"></path>
    </svg>
</div>
""", unsafe_allow_html=True)

# ── Destination strip ──────────────────────────────────────────────────────────
DESTINATIONS = [
    ("🇲🇻 Maldives", "https://images.unsplash.com/photo-1573843981267-be1999ff37cd?w=300&q=70"),
    ("🇮🇩 Bali",     "https://images.unsplash.com/photo-1537996194471-e657df975ab4?w=300&q=70"),
    ("🇹🇭 Phuket",   "https://images.unsplash.com/photo-1589394815804-964ed0be2eb5?w=300&q=70"),
    ("🇬🇷 Santorini","https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?w=300&q=70"),
    ("🇦🇪 Dubai",    "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=300&q=70"),
]

cols = st.columns(5)
for col, (name, img_url) in zip(cols, DESTINATIONS):
    with col:
        st.markdown(f"""
        <div class="dest-card">
            <img src="{img_url}" />
            <div class="dest-label">{name}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Input: boarding pass ────────────────────────────────────────────────────────
st.markdown("""
<div class="ticket-card">
    <div class="ticket-label"><span class="icon">🏖️</span> Boarding Pass — Describe Your Getaway</div>
</div>
""", unsafe_allow_html=True)

QUICK = [
    ("🇦🇪 Dubai · 7d", "Plan a Dubai trip for 7 days"),
    ("🇮🇩 Bali · 5d", "Plan a Bali beach trip for 5 days"),
    ("🇲🇻 Maldives · 4d", "Plan a Maldives honeymoon trip for 4 days"),
    ("🇮🇳 Goa · 3d", "Plan a Goa beach trip for 3 days"),
    ("🇹🇭 Thailand · 10d", "Plan a Thailand backpacking trip for 10 days"),
]
qcols = st.columns(len(QUICK))
quick_fill = ""
for qc, (chip_label, full_query) in zip(qcols, QUICK):
    with qc:
        if st.button(chip_label, key=f"q_{chip_label}", use_container_width=True):
            quick_fill = full_query

user_query = st.text_area(
    "",
    value=quick_fill,
    placeholder="e.g. Plan a relaxing 5-day Bali beach trip including flights, hotels and snorkeling under ₹1.5 lakhs",
    height=100,
    label_visibility="collapsed",
)

generate = st.button("Plan My Trip", use_container_width=True)

# ── Agent pipeline ────────────────────────────────────────────────────────────
AGENT_META = {
    "flight_agent":    ("✈️", "Flight Agent", "01"),
    "hotel_agent":     ("🏨", "Hotel Agent", "02"),
    "itinerary_agent": ("🗓️", "Itinerary Agent", "03"),
    "final_agent":     ("🧠", "Final Agent", "04"),
}

if generate:
    if not user_query.strip():
        st.warning("Tell me where you're headed first — destination, dates, and how many days.")
    else:
        config = {"configurable": {"thread_id": thread_id}}
        collected = {"flight_results": "", "hotel_results": "",
                     "itinerary": "", "final_response": "", "llm_calls": 0}

        st.markdown("---")
        st.markdown(
            "<div class='sec-head'><span class='sun-badge'>☀</span><span class='title'>Agent Pipeline — Live</span></div>",
            unsafe_allow_html=True,
        )

        for chunk in app.stream(
            {
                "messages": [HumanMessage(content=user_query)],
                "user_query": user_query,
                "flight_results": "",
                "hotel_results": "",
                "itinerary": "",
                "llm_calls": 0,
            },
            config=config,
            stream_mode="updates",
        ):
            for node_name, state_update in chunk.items():
                icon, label, num = AGENT_META.get(node_name, ("🔧", node_name, "•"))

                with st.status(f"{icon}  {num} · {label}", state="complete", expanded=True):
                    if node_name == "flight_agent":
                        text = state_update.get("flight_results", "")
                        collected["flight_results"] = text
                        render_agent_body(node_name, text)

                    elif node_name == "hotel_agent":
                        text = state_update.get("hotel_results", "")
                        collected["hotel_results"] = text
                        render_agent_body(node_name, text)

                    elif node_name == "itinerary_agent":
                        text = state_update.get("itinerary", "")
                        collected["itinerary"] = text
                        render_agent_body(node_name, text)

                    elif node_name == "final_agent":
                        msgs = state_update.get("messages", [])
                        text = msgs[-1].content if msgs else ""
                        collected["final_response"] = text
                        render_agent_body(node_name, text)

                    collected["llm_calls"] = state_update.get("llm_calls", collected["llm_calls"])

        # ── Metric strip ──
        status_ok = not (is_missing(collected["flight_results"]) and is_missing(collected["hotel_results"]))
        st.markdown(f"""
        <div class="metric-strip">
            <div class="metric-stub"><div class="metric-val">4</div><div class="metric-lbl">Agents Run</div></div>
            <div class="metric-stub"><div class="metric-val">{collected['llm_calls']}</div><div class="metric-lbl">LLM Calls</div></div>
            <div class="metric-stub"><div class="metric-val">{'✅' if status_ok else '⚠️'}</div><div class="metric-lbl">Status</div></div>
        </div>
        """, unsafe_allow_html=True)

        # ── Final plan postcard ──
        st.markdown(
            "<div class='sec-head'><span class='sun-badge'>✦</span><span class='title'>Your Travel Plan</span></div>",
            unsafe_allow_html=True,
        )
        if not is_missing(collected["final_response"]):
            st.markdown(f"<div class='postcard'>{collected['final_response']}</div>", unsafe_allow_html=True)
        else:
            st.markdown(
                f"<div class='empty-wave'>{FALLBACK_MESSAGES['final_agent']}</div>",
                unsafe_allow_html=True,
            )

        # ── Save file (only real content, never hallucinated placeholders) ──
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"travel_plan_{timestamp}.md"
        save_dir = os.path.join(os.path.dirname(__file__), "travel_plans")
        os.makedirs(save_dir, exist_ok=True)

        flight_text = collected['flight_results'] if not is_missing(collected['flight_results']) else FALLBACK_MESSAGES['flight_agent']
        hotel_text = collected['hotel_results'] if not is_missing(collected['hotel_results']) else FALLBACK_MESSAGES['hotel_agent']
        itinerary_text = collected['itinerary'] if not is_missing(collected['itinerary']) else FALLBACK_MESSAGES['itinerary_agent']
        final_text = collected['final_response'] if not is_missing(collected['final_response']) else FALLBACK_MESSAGES['final_agent']

        file_content = f"""# AgentOdyssey — Travel Plan
**Query:** {user_query}
**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Traveller ID:** {thread_id}

---

## ✈️ Flight Information
{flight_text}

---

## 🏨 Hotel Information
{hotel_text}

---

## 🗓️ Itinerary
{itinerary_text}

---

## 🧠 Final Travel Plan
{final_text}

---
*LLM Calls: {collected['llm_calls']}*
"""
        with open(os.path.join(save_dir, filename), "w", encoding="utf-8") as f:
            f.write(file_content)

        dl_col, info_col = st.columns([1, 3])
        with dl_col:
            st.download_button("⬇️ Download Plan", data=file_content,
                               file_name=filename, mime="text/markdown",
                               use_container_width=True)
        with info_col:
            st.markdown(f"<div class='tag-bar'>🏷️ Auto-saved → <code>travel_plans/{filename}</code></div>",
                        unsafe_allow_html=True)