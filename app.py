"""Streamlit presentation and session state only."""
import json
from pathlib import Path
from time import monotonic

import streamlit as st

from engine import llm
from engine.analyzer import analyze
from engine.brief import brief
from engine.reply import reply

st.set_page_config(page_title="Client Request → Solution Brief Builder", page_icon="📋", layout="wide")
state = st.session_state
samples = json.loads((Path(__file__).parent / "data/test_requests.json").read_text(encoding="utf-8"))


def reset() -> None:
    for key in ("result", "job", "notice", "reply", "brief"):
        state.pop(key, None)


def load_sample() -> None:
    reset()
    state.request = next((s["request"] for s in samples if s["name"] == state.sample), "")


@st.fragment(run_every=0.5)
def poll() -> None:
    job = state.job
    if job.done():
        try:
            opening = job.result()
            if state.reply == state.original:
                state.reply = opening + state.reply.removeprefix("Thanks for reaching out.").replace(
                    "Thanks for sharing", " You shared", 1)
                state.notice = "Opening polished. All checks and questions use local rules."
        except Exception:
            state.notice = "Wording unavailable. Using the local draft."
    elif monotonic() < state.expires:
        st.caption("Polishing the opening in the background…")
        return
    else:
        job.cancel()
        state.notice = "Wording timed out. Using the local draft."
    del state.job
    st.rerun()


def editor(key: str, label: str, height: int) -> None:
    value = st.text_area(label, key=key, height=height)
    with st.container(horizontal=True):
        for ext, mime in (("md", "text/markdown"), ("txt", "text/plain")):
            st.download_button(f"Download .{ext}", value, f"{key}.{ext}", mime, key=f"{key}_{ext}")
    with st.expander("Copy text"):
        st.code(value, language=None, wrap_lines=True)


with st.sidebar:
    st.header("Request library")
    st.selectbox("Load a sample", ["Blank request"] + [s["name"] for s in samples],
                 key="sample", on_change=load_sample)
    st.divider()
    enhance = st.toggle("Polish reply opening", disabled=not llm.available())
    st.caption("Only the request type goes to the provider." if llm.available() else
               "Local rules active. Set GEMINI_API_KEY or GROQ_API_KEY to enable AI wording.")
    st.divider()
    st.markdown("**How readiness works**")
    st.caption("Missing items block work. Partial details become assumptions to confirm. Read-only requests skip write approvals.")

st.title("Client Request → Solution Brief Builder")
st.caption("Check engineering readiness and prepare an editable client reply and one-page brief.")
raw = st.text_area("Client request", height=135, key="request", on_change=reset,
                   placeholder="Paste an email or chat message, or load a sample from the sidebar.")
if st.button("Analyze", type="primary"):
    reset()
    if not raw.strip():
        st.warning("Paste a request or choose a sample to start.")
    else:
        state.result = analyze(raw)
        state.reply = state.original = reply(state.result)
        state.brief = brief(state.result)
        if enhance and llm.available():
            state.job = llm.suggest(state.result.kind)
            state.expires = monotonic() + 6

if "result" in state:
    result = state.result
    color = "red" if result.missing else "green"
    count = len(result.missing)
    noun = "blocker" if count == 1 else "blockers"
    st.subheader(f":{color}-badge[{result.verdict}]  {result.kind} · {count} {noun}")
    st.dataframe([{"Essential": c.label, "Status": c.status, "Evidence": c.evidence or "—"}
                  for c in result.checks], hide_index=True, width="stretch",
                 column_config={"Evidence": st.column_config.TextColumn(width="large")})
    if "job" in state:
        poll()
    if state.get("notice"):
        st.caption(state.notice)
    followup, solution = st.tabs(["Follow-up reply", "Solution Brief"])
    with followup:
        editor("reply", "Edit reply", 230)
    with solution:
        editor("brief", "Edit Markdown", 530)
