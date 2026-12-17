"""ExplainIt — AI study platform for presentation practice.

Run with:  python3 -m streamlit run streamlit_app.py
"""
from __future__ import annotations

import hashlib
import html
import logging
from datetime import date

import streamlit as st

import config
from feedback_engine import generate_feedback
from gemini_service import GeminiError, GeminiService
from pdf_processor import PDFProcessingError, process_pdf
from question_generator import DIFFICULTY_GUIDE, generate_analysis
from samples import sample_material, sample_rubric

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

st.set_page_config(page_title="ExplainIt", page_icon=":material/school:", layout="centered",
                   initial_sidebar_state="collapsed")

N = config.NUM_QUESTIONS
STEPS = [("upload", "Upload"), ("analysis", "Analysis"), ("questions", "Questions"),
         ("practice", "Practice"), ("feedback", "Feedback")]

# --------------------------------------------------------------------------- styling
st.markdown(
    """
<style>
[data-testid="stSidebar"], [data-testid="collapsedControl"] {display:none;}
[data-testid="stApp"] {background:
  radial-gradient(900px 420px at 85% -120px, rgba(30,94,255,.10), transparent 70%),
  radial-gradient(700px 380px at -10% 0px, rgba(124,92,255,.07), transparent 70%), #FBFCFF;}
.block-container {padding-top: 1.6rem; padding-bottom: 4rem; max-width: 900px;}
h1, h2, h3 {letter-spacing:-.025em;}
.ms {font-family:'Material Symbols Rounded'; font-weight:normal; font-style:normal; line-height:1;
  display:inline-block; vertical-align:middle; font-feature-settings:'liga'; -webkit-font-smoothing:antialiased;}

/* buttons */
.stButton > button {border-radius:12px; font-weight:600; padding:.55rem 1rem; transition:transform .12s ease, box-shadow .12s ease;}
.stButton > button:hover:not(:disabled) {transform:translateY(-1px); box-shadow:0 6px 16px rgba(11,37,69,.10);}
.stButton > button[kind="primary"] {background:linear-gradient(135deg,#1E5EFF 0%,#3D7BFF 100%); border:none;
  box-shadow:0 4px 14px rgba(30,94,255,.28);}
.stButton > button[kind="primary"]:hover:not(:disabled) {box-shadow:0 8px 22px rgba(30,94,255,.36);}

/* bordered containers & expanders */
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stExpander"] details {background:#fff;
  box-shadow:0 1px 3px rgba(11,37,69,.05), 0 8px 24px rgba(11,37,69,.04);}
[data-testid="stExpander"] summary {font-weight:600;}

/* file uploader */
[data-testid="stFileUploaderDropzone"] {border:2px dashed #C9D6F2; background:#F6F9FF; border-radius:14px;}
[data-testid="stFileUploaderDropzone"]:hover {border-color:#1E5EFF; background:#EEF3FF;}

/* textarea */
.stTextArea textarea {font-size:1rem; line-height:1.6; background:#fff;}

/* brand */
.ei-brand {display:flex; align-items:center; gap:.6rem; margin-bottom:1.4rem;}
.ei-logo {width:36px; height:36px; border-radius:11px; background:linear-gradient(135deg,#0B2545,#1E5EFF);
  color:#fff; display:flex; align-items:center; justify-content:center; box-shadow:0 4px 12px rgba(30,94,255,.3);}
.ei-logo .ms {font-size:21px;}
.ei-name {font-weight:800; font-size:1.25rem; color:#0B2545; letter-spacing:-.02em;}
.ei-name span {color:#1E5EFF;}

/* stepper */
.ei-steps {display:flex; align-items:center; margin:0 0 2rem 0;}
.ei-step {display:flex; align-items:center; gap:.5rem; color:#94A0B4; font-size:.85rem; font-weight:600; white-space:nowrap;}
.ei-dot {width:30px; height:30px; border-radius:50%; border:2px solid #DCE3EE; background:#fff; display:flex;
  align-items:center; justify-content:center; font-size:.8rem; font-weight:700; color:#94A0B4;}
.ei-dot .ms {font-size:17px;}
.ei-step.done {color:#0B2545;} .ei-step.done .ei-dot {background:#1E5EFF; border-color:#1E5EFF; color:#fff;}
.ei-step.active {color:#1E5EFF;} .ei-step.active .ei-dot {border-color:#1E5EFF; color:#1E5EFF; box-shadow:0 0 0 5px rgba(30,94,255,.14);}
.ei-line {flex:1; height:2px; background:#E3E8F0; margin:0 .6rem; border-radius:2px; min-width:12px;}
.ei-line.done {background:#1E5EFF;}
@media (max-width: 700px) {.ei-step .lbl {display:none;} .ei-step.active .lbl {display:inline;}}

/* hero */
.ei-hero {position:relative; overflow:hidden; padding:2.8rem 2.4rem; border-radius:24px; color:#fff; margin-bottom:1.2rem;
  background:radial-gradient(600px 300px at 100% 0%, rgba(61,123,255,.55), transparent 60%),
             radial-gradient(500px 300px at 0% 100%, rgba(124,92,255,.35), transparent 60%), #0B2545;
  box-shadow:0 20px 50px rgba(11,37,69,.25); display:grid; grid-template-columns:1.25fr 1fr; gap:2rem; align-items:center;}
.ei-hero h1 {color:#fff; font-size:2.6rem; line-height:1.08; margin:0 0 1rem 0; font-weight:800; letter-spacing:-.035em; padding:0;}
.ei-hero h1 em {font-style:normal; background:linear-gradient(90deg,#8FB3FF,#C4B5FD); -webkit-background-clip:text;
  background-clip:text; color:transparent;}
.ei-hero p {color:#C9D6F2; font-size:1.05rem; line-height:1.55; margin:0;}
.ei-pill {display:inline-flex; align-items:center; gap:.35rem; font-size:.75rem; font-weight:700; letter-spacing:.04em;
  color:#C9D6F2; background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14); padding:.3rem .7rem;
  border-radius:999px; margin-bottom:1rem;}
.ei-pill .ms {font-size:15px; color:#8FB3FF;}
.ei-mock {background:rgba(255,255,255,.96); color:#0B2545; border-radius:18px; padding:1.1rem; transform:rotate(1.5deg);
  box-shadow:0 18px 40px rgba(0,0,0,.28);}
.ei-mock .top {display:flex; justify-content:space-between; align-items:center; font-size:.72rem; font-weight:700;
  color:#1E5EFF; letter-spacing:.05em; text-transform:uppercase; margin-bottom:.5rem;}
.ei-mock .q {font-weight:600; font-size:.95rem; line-height:1.4; margin-bottom:.8rem;}
.ei-mock .bar {height:6px; border-radius:6px; background:#EEF3FF; overflow:hidden; margin-bottom:.8rem;}
.ei-mock .bar i {display:block; height:100%; width:60%; background:linear-gradient(90deg,#1E5EFF,#7C5CFF);}
.ei-mock .fb {display:flex; gap:.45rem; align-items:flex-start; font-size:.8rem; color:#334155; margin-top:.35rem;}
.ei-mock .fb .ms {font-size:16px;}
@media (max-width: 760px) {.ei-hero {grid-template-columns:1fr; padding:2rem 1.5rem;} .ei-mock {display:none;} .ei-hero h1 {font-size:2rem;}}

/* stats strip */
.ei-stats {display:grid; grid-template-columns:repeat(3,1fr); gap:.8rem; margin:1.2rem 0 .4rem 0;}
.ei-stat {background:#fff; border:1px solid #E3E8F0; border-radius:16px; padding:.9rem 1rem; display:flex; gap:.75rem; align-items:center;
  box-shadow:0 1px 3px rgba(11,37,69,.04);}
.ei-stat b {display:block; font-size:1.15rem; font-weight:800; color:#0B2545; line-height:1.2;}
.ei-stat span.t {font-size:.8rem; color:#64748B;}

/* icon badge */
.ei-ico {width:40px; height:40px; border-radius:12px; display:flex; align-items:center; justify-content:center; flex-shrink:0;}
.ei-ico .ms {font-size:22px;}
.c-blue {background:#EAF0FF; color:#1E5EFF;} .c-violet {background:#F1EDFF; color:#7C5CFF;}
.c-green {background:#E7F8EF; color:#12965A;} .c-amber {background:#FFF4E0; color:#D97706;} .c-red {background:#FDECEC; color:#DC2626;}

/* cards */
.ei-card {border:1px solid #E3E8F0; border-radius:18px; padding:1.2rem; background:#fff; height:100%;
  box-shadow:0 1px 3px rgba(11,37,69,.04); transition:transform .15s ease, box-shadow .15s ease;}
.ei-card:hover {transform:translateY(-3px); box-shadow:0 12px 28px rgba(11,37,69,.09);}
.ei-card h4 {margin:.8rem 0 .3rem 0; font-size:1rem; font-weight:700; color:#0B2545; padding:0;}
.ei-card p {margin:0; font-size:.88rem; line-height:1.5; color:#4A5568;}
.ei-card .stepno {float:right; font-size:.75rem; font-weight:800; color:#C3CDDD;}

.ei-section {display:flex; align-items:center; gap:.5rem; font-size:1.25rem; font-weight:800; color:#0B2545;
  letter-spacing:-.02em; margin:2.2rem 0 .9rem 0;}
.ei-kicker {font-size:.75rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:#1E5EFF; margin-bottom:.2rem;}
.ei-cta {margin-top:2.2rem; padding:1.6rem 1.8rem; border-radius:20px; background:linear-gradient(135deg,#EEF3FF,#F4F0FF);
  border:1px solid #DCE5FB; display:flex; align-items:center; gap:1rem;}
.ei-cta h3 {margin:0; font-size:1.15rem; font-weight:800; padding:0;} .ei-cta p {margin:.2rem 0 0 0; color:#4A5568; font-size:.92rem;}

/* question cards */
.ei-q {display:flex; gap:1rem; border:1px solid #E3E8F0; border-radius:18px; padding:1.1rem 1.2rem; margin-bottom:.85rem;
  background:#fff; box-shadow:0 1px 3px rgba(11,37,69,.04);}
.ei-qn {width:40px; height:40px; border-radius:12px; flex-shrink:0; display:flex; align-items:center; justify-content:center;
  font-weight:800; color:#fff; background:linear-gradient(135deg,#1E5EFF,#7C5CFF);}
.ei-q .lbl {font-size:.72rem; font-weight:700; color:#1E5EFF; letter-spacing:.06em; text-transform:uppercase;}
.ei-q .txt {font-size:1.05rem; color:#0B2545; margin:.15rem 0 .55rem 0; font-weight:600; line-height:1.45;}
.ei-q.big {padding:1.5rem; border:none; background:linear-gradient(135deg,#0B2545,#163A6B); box-shadow:0 14px 34px rgba(11,37,69,.22);}
.ei-q.big .txt {color:#fff; font-size:1.2rem;} .ei-q.big .lbl {color:#8FB3FF;}
.ei-tag {display:inline-flex; align-items:center; gap:.25rem; font-size:.74rem; font-weight:600; padding:.2rem .6rem;
  border-radius:999px; background:#F1F4F9; color:#4A5568; margin:0 .3rem .3rem 0;}
.ei-tag.skill {background:#EAF0FF; color:#1E5EFF;} .ei-tag.rub {background:#F1EDFF; color:#6D4AFF;}
.ei-tip {display:flex; gap:.6rem; align-items:flex-start; font-size:.88rem; color:#334155; background:#FFF9EB;
  border:1px solid #FCE7B2; border-radius:14px; padding:.75rem .9rem; margin:.2rem 0 .9rem 0;}
.ei-tip .ms {color:#D97706; font-size:20px;}

/* practice header with ring */
.ei-prog {display:flex; align-items:center; gap:1.1rem; padding:1rem 1.2rem; border-radius:18px; background:#fff;
  border:1px solid #E3E8F0; margin-bottom:1rem; box-shadow:0 1px 3px rgba(11,37,69,.04);}
.ei-ring {width:62px; height:62px; border-radius:50%; display:flex; align-items:center; justify-content:center; flex-shrink:0;}
.ei-ring div {width:48px; height:48px; border-radius:50%; background:#fff; display:flex; align-items:center; justify-content:center;
  font-weight:800; font-size:.95rem; color:#0B2545;}
.ei-prog h3 {margin:0; font-size:1.1rem; font-weight:800; padding:0;} .ei-prog p {margin:.15rem 0 0 0; color:#64748B; font-size:.9rem;}

/* feedback summary */
.ei-result {padding:1.6rem 1.8rem; border-radius:22px; color:#fff; margin-bottom:1rem;
  background:radial-gradient(500px 240px at 100% 0%, rgba(61,123,255,.5), transparent 60%), #0B2545;
  box-shadow:0 16px 40px rgba(11,37,69,.22);}
.ei-result h2 {color:#fff; margin:.2rem 0 .4rem 0; font-size:1.6rem; font-weight:800; padding:0;}
.ei-result p {color:#C9D6F2; margin:0; line-height:1.55;}
.ei-tiles {display:grid; grid-template-columns:repeat(3,1fr); gap:.7rem; margin-top:1.2rem;}
.ei-tile {background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14); border-radius:14px; padding:.8rem .9rem;}
.ei-tile b {font-size:1.5rem; font-weight:800; display:block;} .ei-tile span {font-size:.8rem; color:#C9D6F2;}
@media (max-width: 640px) {.ei-stats, .ei-tiles {grid-template-columns:1fr;} .ei-result {padding:1.3rem;}}
.ei-tile.g b {color:#6EE7B7;} .ei-tile.a b {color:#FCD34D;} .ei-tile.r b {color:#FCA5A5;}
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------- state
DEFAULTS = {
    "step": "home",
    "material": None, "rubric": None,
    "material_fid": None, "rubric_fid": None,
    "analysis": None, "analysis_key": None,
    "answers": [""] * N, "current_q": 0,
    "feedback": None, "feedback_key": None,
    "pending": None, "error": None,
    "difficulty": "Balanced", "after_analysis": "analysis",
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v if not isinstance(v, list) else list(v)
ss = st.session_state


def go(step: str) -> None:
    ss.step = step
    ss.error = None


def docs_key():
    if ss.material and ss.rubric:
        return (ss.material.file_hash, ss.rubric.file_hash, ss.difficulty)
    return None


def reset_downstream() -> None:
    ss.analysis = None
    ss.analysis_key = None
    ss.answers = [""] * N
    ss.current_q = 0
    ss.feedback = None
    ss.feedback_key = None
    for i in range(N):
        ss.pop(f"ans_{i}", None)


def load_samples() -> None:
    ss.material, ss.rubric = sample_material(), sample_rubric()
    ss.material_err = ss.rubric_err = None
    reset_downstream()
    go("upload")


def request_analysis(next_step: str) -> None:
    ss.pending, ss.error, ss.after_analysis = "analyze", None, next_step


def start_over() -> None:
    for k in list(ss.keys()):
        del ss[k]


# --------------------------------------------------------------------------- shared UI
def ms(name: str, cls: str = "") -> str:
    """Material Symbols icon (font bundled with Streamlit)."""
    return f'<span class="ms {cls}">{name}</span>'


def brand() -> None:
    st.markdown(f'<div class="ei-brand"><div class="ei-logo">{ms("school")}</div>'
                '<div class="ei-name">Explain<span>It</span></div></div>', unsafe_allow_html=True)


def stepper(current: str) -> None:
    idx = [s for s, _ in STEPS].index(current)
    parts = []
    for i, (_, label) in enumerate(STEPS):
        state = "active" if i == idx else ("done" if i < idx else "")
        dot = ms("check") if i < idx else str(i + 1)
        if i:
            parts.append(f'<div class="ei-line {"done" if i <= idx else ""}"></div>')
        parts.append(f'<div class="ei-step {state}"><div class="ei-dot">{dot}</div><span class="lbl">{label}</span></div>')
    st.markdown(f'<div class="ei-steps">{"".join(parts)}</div>', unsafe_allow_html=True)


def show_error() -> None:
    if ss.error:
        st.error(ss.error, icon=":material/error:")


def get_service() -> GeminiService:
    return GeminiService()  # raises MissingAPIKeyError with a friendly message


# --------------------------------------------------------------------------- pages
def page_home() -> None:
    brand()
    st.markdown(
        f"""<div class="ei-hero"><div>
        <div class="ei-pill">{ms("auto_awesome")} AI PRESENTATION COACH</div>
        <h1>Prepare smarter.<br><em>Present with confidence.</em></h1>
        <p>Upload your presentation and assignment rubric to generate personalized practice questions
        and improve your understanding before presenting.</p></div>
        <div class="ei-mock"><div class="top"><span>Question 2 of 5</span><span>Rubric: Explains process</span></div>
        <div class="q">Explain how the Calvin cycle uses ATP and NADPH to build sugars.</div>
        <div class="bar"><i></i></div>
        <div class="fb"><span class="ms" style="color:#12965A">check_circle</span>You explained the inputs clearly.</div>
        <div class="fb"><span class="ms" style="color:#D97706">lightbulb</span>Add where the energy comes from.</div>
        </div></div>""",
        unsafe_allow_html=True,
    )
    c1, c2, _ = st.columns([1, 1, 1])
    c1.button("Get Started", type="primary", icon=":material/rocket_launch:", on_click=go, args=("upload",),
              use_container_width=True)
    c2.button("Try a sample", icon=":material/science:", on_click=load_samples, use_container_width=True,
              help="Load a sample presentation and rubric to see how ExplainIt works")

    stats = [("quiz", "c-blue", "5 questions", "built from your own slides"),
             ("fact_check", "c-violet", "Rubric-aware", "aimed at what gets graded"),
             ("timer", "c-green", "~15 minutes", "for a full practice round")]
    st.markdown('<div class="ei-stats">' + "".join(
        f'<div class="ei-stat"><div class="ei-ico {c}">{ms(i)}</div><div><b>{t}</b><span class="t">{d}</span></div></div>'
        for i, c, t, d in stats) + "</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="ei-section">How it works</div>', unsafe_allow_html=True)
    steps = [
        ("upload_file", "c-blue", "Upload", "Drop in your presentation and your teacher's rubric as PDFs."),
        ("psychology", "c-violet", "Analyze", "ExplainIt finds the key concepts and what your teacher will grade."),
        ("edit_note", "c-amber", "Practice", "Answer five questions as if you're standing in front of the class."),
        ("trending_up", "c-green", "Improve", "See what you nailed, what's missing and how to level up."),
    ]
    cols = st.columns(4)
    for n, (col, (icon, color, title, text)) in enumerate(zip(cols, steps), start=1):
        col.markdown(f'<div class="ei-card"><span class="stepno">0{n}</span><div class="ei-ico {color}">{ms(icon)}</div>'
                     f'<h4>{title}</h4><p>{text}</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="ei-section">Why students use ExplainIt</div>', unsafe_allow_html=True)
    benefits = [
        ("target", "c-blue", "Rubric-aware", "Questions target exactly what your teacher will grade."),
        ("verified", "c-green", "Grounded in your work", "Everything comes from your own documents. Nothing is made up."),
        ("mic", "c-violet", "Practice out loud", "Type or speak your answers, just like when you present."),
    ]
    cols = st.columns(3)
    for col, (icon, color, title, text) in zip(cols, benefits):
        col.markdown(f'<div class="ei-card"><div class="ei-ico {color}">{ms(icon)}</div><h4>{title}</h4><p>{text}</p></div>',
                     unsafe_allow_html=True)

    st.markdown(f"""<div class="ei-cta"><div class="ei-ico c-blue">{ms("bolt")}</div><div>
        <h3>Presenting soon?</h3><p>Run one practice round now. It takes about 15 minutes.</p></div></div>""",
                unsafe_allow_html=True)
    c1, _ = st.columns([1, 2])
    c1.button("Start practicing", key="cta_bottom", type="primary", icon=":material/arrow_forward:", on_click=go,
              args=("upload",), use_container_width=True)


def _handle_upload(kind: str, uploaded, max_chars: int) -> None:
    """Process a newly uploaded file once (by file_id) and store the result in session state."""
    if uploaded is None or uploaded.file_id == ss[f"{kind}_fid"]:
        return
    ss[f"{kind}_fid"] = uploaded.file_id
    try:
        with st.spinner(f"Reading {uploaded.name}…"):
            doc = process_pdf(uploaded.name, uploaded.getvalue(), max_chars)
    except PDFProcessingError as exc:
        ss[kind] = None
        ss[f"{kind}_err"] = f"{uploaded.name}: {exc}"
        return
    ss[f"{kind}_err"] = None
    old = ss[kind]
    ss[kind] = doc
    if old is None or old.file_hash != doc.file_hash:
        reset_downstream()


def _remove_doc(kind: str) -> None:
    ss[kind] = None
    ss[f"{kind}_err"] = None
    reset_downstream()


def upload_section(kind: str, title: str, help_text: str, icon: str, max_chars: int) -> None:
    with st.container(border=True):
        st.markdown(f"#### {icon} {title}")
        st.caption(help_text)
        uploaded = st.file_uploader(f"Upload {title} PDF", type=["pdf"], key=f"up_{kind}",
                                    label_visibility="collapsed", max_upload_size=config.MAX_FILE_MB)
        _handle_upload(kind, uploaded, max_chars)
        err = ss.get(f"{kind}_err")
        doc = ss[kind]
        if err:
            st.error(err, icon=":material/error:")
        elif doc:
            c1, c2 = st.columns([5, 1], vertical_alignment="center")
            c1.success(f"**{doc.filename}** · {doc.page_count} page{'s' if doc.page_count != 1 else ''} · "
                       f"{doc.char_count:,} characters", icon=":material/check_circle:")
            c2.button("Remove", key=f"rm_{kind}", on_click=_remove_doc, args=(kind,), use_container_width=True)
            if doc.truncated:
                st.warning(f"This document is long; only the first {max_chars:,} characters will be analyzed.",
                           icon=":material/content_cut:")
            if doc.empty_pages:
                st.caption(f"{doc.empty_pages} page(s) had no extractable text (e.g. images only) and were skipped.")
            st.caption("To replace this file, upload a new PDF above.")


def page_upload() -> None:
    brand()
    stepper("upload")
    st.markdown("## Upload your documents")
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    c1.markdown("Add both PDFs below. Text is extracted in memory and never saved.")
    c2.button("Use samples", icon=":material/science:", on_click=load_samples, use_container_width=True,
              help="Load a sample presentation and rubric")
    upload_section("material", "Presentation / Study Material",
                   "Your slides, script, research notes or study guide (text-based PDF).",
                   ":material/slideshow:", config.MAX_MATERIAL_CHARS)
    upload_section("rubric", "Assignment Rubric",
                   "Your teacher's rubric or assignment requirements (text-based PDF).",
                   ":material/checklist:", config.MAX_RUBRIC_CHARS)

    with st.container(border=True):
        st.markdown("#### :material/tune: Question difficulty")
        ss.difficulty_pick = ss.difficulty
        st.segmented_control("Question difficulty", list(DIFFICULTY_GUIDE), key="difficulty_pick",
                             label_visibility="collapsed",
                             on_change=lambda: ss.update(difficulty=ss.difficulty_pick or ss.difficulty))
        st.caption({"Warm-up": "Core ideas and definitions. Good for your first round.",
                    "Balanced": "A mix of understanding, reasoning and application.",
                    "Challenge": "Tough follow-up questions like a strict teacher would ask."}[ss.difficulty])

    ready = ss.material is not None and ss.rubric is not None
    show_error()
    if not ready:
        missing = [n for n, d in (("presentation", ss.material), ("rubric", ss.rubric)) if d is None]
        st.info(f"Upload your {' and '.join(missing)} to continue.", icon=":material/info:")

    c1, c2 = st.columns(2)
    c1.button("Back", icon=":material/arrow_back:", on_click=go, args=("home",), use_container_width=True)
    if ss.analysis is not None and ss.analysis_key == docs_key():
        c2.button("View analysis", type="primary", icon=":material/arrow_forward:", on_click=go,
                  args=("analysis",), use_container_width=True)
    else:
        c2.button("Analyze documents", type="primary", icon=":material/auto_awesome:", disabled=not ready or
                  ss.pending is not None, on_click=request_analysis, args=("analysis",), use_container_width=True)

    if ss.pending == "analyze":
        run_analysis()


def run_analysis() -> None:
    key = docs_key()
    try:
        with st.status("Analyzing your documents…", expanded=True) as status:
            st.write("Reading your presentation and rubric")
            service = get_service()
            st.write("Identifying key concepts and grading criteria")
            st.write(f"Writing {N} practice questions ({ss.difficulty})")
            result = generate_analysis(service, ss.material.text, ss.rubric.text, ss.difficulty)
            status.update(label="Analysis complete", state="complete")
    except GeminiError as exc:
        ss.error = str(exc)
        ss.pending = None
        st.rerun()
        return
    except Exception:
        logging.getLogger("explainit").exception("Unexpected analysis failure")
        ss.error = "Something went wrong while analyzing your documents. Please try again."
        ss.pending = None
        st.rerun()
        return
    ss.analysis, ss.analysis_key = result, key
    ss.answers = [""] * N
    ss.current_q = 0
    ss.feedback = None
    ss.pending = None
    go(ss.after_analysis)
    st.rerun()


def _bullets(items: list[str]) -> None:
    if items:
        st.markdown("\n".join(f"- {i}" for i in items))
    else:
        st.caption("None identified.")


def page_analysis() -> None:
    a = ss.analysis
    if a is None:
        go("upload"); st.rerun()
    brand()
    stepper("analysis")
    st.markdown("## Document analysis")
    with st.container(border=True):
        st.markdown(f"#### :material/topic: {a.main_topic}")
        st.write(a.summary)
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        st.markdown("**:material/lightbulb: Key concepts**")
        _bullets(a.key_concepts)
    with c2, st.container(border=True):
        st.markdown("**:material/translate: Key terminology**")
        _bullets(a.key_terms)
    with st.container(border=True):
        st.markdown("**:material/checklist: What your rubric requires**")
        if a.rubric_criteria:
            for c in a.rubric_criteria:
                st.markdown(f"- **{c.criterion}** — {c.expectation}")
        else:
            st.caption("No clear grading criteria were found in the rubric.")
    with st.container(border=True):
        st.markdown("**:material/target: Where you must show understanding**")
        _bullets(a.focus_areas)
    if a.limitations:
        st.warning("**Limitations of your documents**\n\n" + "\n".join(f"- {l}" for l in a.limitations),
                   icon=":material/report:")
    c1, c2 = st.columns(2)
    c1.button("Back to uploads", icon=":material/arrow_back:", on_click=go, args=("upload",),
              use_container_width=True)
    c2.button("See practice questions", type="primary", icon=":material/arrow_forward:", on_click=go,
              args=("questions",), use_container_width=True)


SKILL_ICONS = {"explanation": "record_voice_over", "reasoning": "psychology", "application": "build",
               "comparison": "compare_arrows", "evaluation": "balance"}
SKILL_TIPS = {
    "explanation": "Explain it step by step, as if a classmate had never heard of it.",
    "reasoning": "Say why, not just what. Use “because” and “which means”.",
    "application": "Use a concrete example from your material to show how it works in practice.",
    "comparison": "Name the key similarities and differences, then say which matters most.",
    "evaluation": "Take a position and back it up with evidence from your material.",
}


def question_card(q, show_meta: bool = True, big: bool = False) -> str:
    tags = ""
    if show_meta:
        skill = q.skill.lower().strip()
        tags = f'<span class="ei-tag skill">{ms(SKILL_ICONS.get(skill, "help"))} {html.escape(q.skill.capitalize())}</span>'
        if q.focus:
            tags += f'<span class="ei-tag">{html.escape(q.focus)}</span>'
        tags += "".join(f'<span class="ei-tag rub">{ms("fact_check")} {html.escape(c)}</span>' for c in q.rubric_criteria)
    label = f"Question {q.number} of {N}" if big else f"Question {q.number}"
    return (f'<div class="ei-q{" big" if big else ""}"><div class="ei-qn">{q.number}</div><div>'
            f'<div class="lbl">{label}</div><div class="txt">{html.escape(q.question)}</div>{tags}</div></div>')


def page_questions() -> None:
    a = ss.analysis
    if a is None:
        go("upload"); st.rerun()
    brand()
    stepper("questions")
    st.markdown('<div class="ei-kicker">Your questions are ready</div>', unsafe_allow_html=True)
    st.markdown("## 5 questions to master before you present")
    st.markdown("Each one comes from your material and targets what your rubric grades.")
    for q in a.questions:
        st.markdown(question_card(q), unsafe_allow_html=True)
    show_error()
    c1, c2, c3 = st.columns(3)
    c1.button("Back", icon=":material/arrow_back:", on_click=go, args=("analysis",), use_container_width=True)
    c2.button("Regenerate", icon=":material/refresh:", disabled=ss.pending is not None,
              on_click=request_analysis, args=("questions",), use_container_width=True,
              help="Generate a new set of five questions (clears your answers)")
    c3.button("Start practicing", type="primary", icon=":material/edit_note:", on_click=go, args=("practice",),
              use_container_width=True)
    if ss.pending == "analyze":
        run_analysis()


def _save_answer(i: int) -> None:
    ss.answers[i] = ss[f"ans_{i}"]


def _set_q(i: int) -> None:
    ss.current_q = i


def render_hint(q, a) -> None:
    st.markdown(f"**Focus on:** {q.focus}")
    text = f"{q.question} {q.focus}".lower()
    terms = [t for t in a.key_terms if t.lower() in text] or a.key_terms[:4]
    if terms:
        st.markdown("**Key terms to use:** " + ", ".join(terms))
    lookup = {c.criterion.lower(): c.expectation for c in a.rubric_criteria}
    for c in q.rubric_criteria:
        st.markdown(f"**Your teacher is looking for:** {lookup.get(c.lower(), c)}")


def handle_recording(i: int, audio) -> None:
    """Transcribe a new recording once and append it to the answer."""
    data = audio.getvalue()
    digest = hashlib.sha256(data).hexdigest()
    if ss.get(f"rec_hash_{i}") == digest:
        return
    ss[f"rec_hash_{i}"] = digest
    try:
        with st.spinner("Typing up what you said…"):
            text = get_service().transcribe(data, audio.type or "audio/wav")
    except GeminiError as exc:
        ss.voice_msg = ("err", str(exc))
        return
    except Exception:
        logging.getLogger("explainit").exception("Unexpected transcription failure")
        ss.voice_msg = ("err", "Something went wrong while transcribing. Please try again.")
        return
    current = ss.answers[i].strip()
    ss.answers[i] = f"{current}\n\n{text}" if current else text
    ss.voice_msg = ("ok", "Added your spoken answer below. Edit it if anything was misheard.")
    st.rerun()  # refresh progress ring and question status


def page_practice() -> None:
    a = ss.analysis
    if a is None:
        go("upload"); st.rerun()
    brand()
    stepper("practice")
    answered = [bool(x.strip()) for x in ss.answers]
    done = sum(answered)
    pct = int(done / N * 100)
    msgs = ["Let's warm up. Start with whichever question feels easiest.",
            "Nice start! Keep the momentum going.",
            "You're building up speed.",
            "More than halfway there!",
            "Just one left. Finish strong!",
            "All done! Submit when you're ready for feedback."]
    st.markdown(
        f'<div class="ei-prog"><div class="ei-ring" style="background:conic-gradient(#1E5EFF {pct}%, #E8EEF9 0)">'
        f'<div>{done}/{N}</div></div><div><h3>{done} of {N} answered</h3><p>{msgs[done]}</p></div></div>',
        unsafe_allow_html=True)

    nav = st.columns(N)
    for i, col in enumerate(nav):
        icon = ":material/check_circle:" if answered[i] else ":material/radio_button_unchecked:"
        col.button(f"Q{i + 1}", key=f"nav_{i}", icon=icon, on_click=_set_q, args=(i,),
                   type="primary" if i == ss.current_q else "secondary", use_container_width=True)

    i = ss.current_q
    q = a.questions[i]
    st.markdown(question_card(q, show_meta=False, big=True), unsafe_allow_html=True)
    tip = SKILL_TIPS.get(q.skill.lower().strip())
    if tip:
        st.markdown(f'<div class="ei-tip">{ms("tips_and_updates")}<div><b>Tip:</b> {html.escape(tip)}</div></div>',
                    unsafe_allow_html=True)
    hint_col, mic_col = st.columns([1, 2], vertical_alignment="bottom")
    with hint_col.popover("Need a hint?", icon=":material/lightbulb:", use_container_width=True):
        render_hint(q, a)
    with mic_col:
        audio = st.audio_input("Or answer out loud (we'll type it for you)", key=f"rec_{i}")
    if audio is not None:
        handle_recording(i, audio)
    if ss.get("voice_msg"):
        kind, msg = ss.pop("voice_msg")
        (st.success if kind == "ok" else st.error)(msg, icon=":material/mic:")

    ss[f"ans_{i}"] = ss.answers[i]  # restore saved answer into the widget
    st.text_area("Your answer", key=f"ans_{i}", height=220, max_chars=config.MAX_ANSWER_CHARS,
                 placeholder="Explain in your own words, as if you were answering during your presentation…",
                 on_change=_save_answer, args=(i,))
    st.caption("Saved automatically when you click away or switch questions.")

    c1, c2 = st.columns(2)
    c1.button("Previous", icon=":material/arrow_back:", disabled=i == 0, on_click=_set_q, args=(i - 1,),
              use_container_width=True)
    c2.button("Next", icon=":material/arrow_forward:", disabled=i == N - 1, on_click=_set_q, args=(i + 1,),
              use_container_width=True)

    st.divider()
    show_error()
    all_done = all(answered)
    have_current_feedback = ss.feedback is not None and ss.feedback_key == tuple(ss.answers)
    c1, c2 = st.columns(2)
    c1.button("Back to questions", icon=":material/list:", on_click=go, args=("questions",),
              use_container_width=True)
    if have_current_feedback:
        c2.button("View feedback", type="primary", icon=":material/arrow_forward:", on_click=go,
                  args=("feedback",), use_container_width=True)
    else:
        c2.button("Submit for feedback", type="primary", icon=":material/send:",
                  disabled=not all_done or ss.pending is not None,
                  on_click=lambda: ss.update(pending="feedback", error=None), use_container_width=True)
    if not all_done:
        st.caption(f"Answer all {N} questions to submit.")

    if ss.pending == "feedback":
        run_feedback()


def run_feedback() -> None:
    answers = list(ss.answers)
    try:
        with st.spinner("Reviewing your answers against your material and rubric…"):
            result = generate_feedback(get_service(), ss.material.text, ss.rubric.text, ss.analysis, answers)
    except GeminiError as exc:
        ss.error = str(exc)
        ss.pending = None
        st.rerun()
        return
    except Exception:
        logging.getLogger("explainit").exception("Unexpected feedback failure")
        ss.error = "Something went wrong while generating feedback. Please try again."
        ss.pending = None
        st.rerun()
        return
    ss.feedback, ss.feedback_key = result, tuple(answers)
    ss.pending = None
    go("feedback")
    st.rerun()


STATUS_STYLE = {"addressed": ("green", ":material/check:"),
                "partially addressed": ("orange", ":material/remove:"),
                "not addressed": ("red", ":material/close:")}


def page_feedback() -> None:
    fb, a = ss.feedback, ss.analysis
    if fb is None or a is None:
        go("practice" if a else "upload"); st.rerun()
    brand()
    stepper("feedback")
    statuses = [r.status for item in fb.answers for r in item.rubric_alignment]
    counts = {k: statuses.count(k) for k in STATUS_STYLE}
    st.markdown(
        f'<div class="ei-result"><div class="ei-pill">{ms("insights")} YOUR FEEDBACK</div>'
        f'<h2>Here\'s how you did</h2><p>{html.escape(fb.overall_summary)}</p>'
        f'<div class="ei-tiles"><div class="ei-tile g"><b>{counts["addressed"]}</b><span>rubric points covered</span></div>'
        f'<div class="ei-tile a"><b>{counts["partially addressed"]}</b><span>partly covered</span></div>'
        f'<div class="ei-tile r"><b>{counts["not addressed"]}</b><span>still to cover</span></div></div></div>',
        unsafe_allow_html=True)
    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**:material/star: Strengths**")
            _bullets(fb.strengths)
        with c2:
            st.markdown("**:material/flag: Review before presenting**")
            _bullets(fb.priorities)

    for q, item in zip(a.questions, fb.answers):
        sts = {r.status for r in item.rubric_alignment}
        exp_icon = (":material/error:" if "not addressed" in sts else ":material/pending:" if "partially addressed" in sts
                    else ":material/check_circle:" if sts else ":material/help:")
        with st.expander(f"Question {q.number}: {q.question}", expanded=q.number == 1, icon=exp_icon):
            st.markdown("**Your answer**")
            st.markdown(f"> {ss.feedback_key[q.number - 1].strip()}".replace("\n", "\n> "))
            st.write(item.summary)
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**:material/check_circle: What you explained well**")
                _bullets(item.correct_points)
            with c2:
                st.markdown("**:material/help: What's missing**")
                _bullets(item.missing_points)
            st.markdown("**:material/trending_up: How to improve**")
            _bullets(item.improvements)
            if item.example_answer.strip():
                st.markdown("**:material/auto_stories: What a strong answer could look like**")
                st.info(item.example_answer, icon=":material/school:")
            st.markdown("**:material/checklist: Rubric expectations**")
            if item.rubric_alignment:
                for r in item.rubric_alignment:
                    color, icon = STATUS_STYLE.get(r.status, ("gray", ":material/info:"))
                    st.badge(f"{r.criterion} — {r.status}", color=color, icon=icon)
                    st.caption(r.explanation)
            else:
                st.caption("No rubric criteria could be confirmed for this answer from your documents.")

    st.markdown('<div class="ei-section">What next?</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.button("Revise my answers", icon=":material/edit:", on_click=go, args=("practice",),
              use_container_width=True)
    c2.button("New round of questions", type="primary", icon=":material/refresh:", on_click=new_round,
              use_container_width=True, help="Generate 5 fresh questions from the same documents")
    c1, c2 = st.columns(2)
    c1.download_button("Download feedback report", data=build_report(a, fb, ss.feedback_key),
                       file_name=f"ExplainIt feedback {date.today().isoformat()}.md", mime="text/markdown",
                       icon=":material/download:", use_container_width=True)
    c2.button("Start over", icon=":material/restart_alt:", on_click=start_over, use_container_width=True)


def new_round() -> None:
    go("questions")
    request_analysis("questions")


def build_report(a, fb, answers) -> str:
    lines = [f"# ExplainIt feedback report", f"_{date.today():%B %d, %Y}_", "",
             f"**Topic:** {a.main_topic}", "", "## Overall", fb.overall_summary, "", "**Strengths**"]
    lines += [f"- {x}" for x in fb.strengths] + ["", "**Review before presenting**"]
    lines += [f"- {x}" for x in fb.priorities] + [""]
    for q, item in zip(a.questions, fb.answers):
        lines += [f"## Question {q.number}", f"**{q.question}**", "", "**Your answer**", "",
                  "> " + answers[q.number - 1].strip().replace("\n", "\n> "), "", item.summary, "",
                  "**What you explained well**"]
        lines += [f"- {x}" for x in item.correct_points] + ["", "**What's missing**"]
        lines += [f"- {x}" for x in item.missing_points] + ["", "**How to improve**"]
        lines += [f"- {x}" for x in item.improvements] + [""]
        if item.example_answer.strip():
            lines += ["**What a strong answer could look like**", item.example_answer, ""]
        if item.rubric_alignment:
            lines += ["**Rubric expectations**"]
            lines += [f"- {r.criterion}: {r.status}. {r.explanation}" for r in item.rubric_alignment] + [""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- router
if ss.step != "home" and config.get_api_key() is None:
    st.warning("No Gemini API key is configured. Add `GEMINI_API_KEY` to `.streamlit/secrets.toml` and restart "
               "the app. Uploads work, but analysis and feedback need the key.", icon=":material/key:")

PAGES = {"home": page_home, "upload": page_upload, "analysis": page_analysis,
         "questions": page_questions, "practice": page_practice, "feedback": page_feedback}
PAGES.get(ss.step, page_home)()
