import requests
import streamlit as st

import config
import db
import llm
import prompts

from service_progress import get_student_step, sync_session_progress
from service_scoring import run_auto_score
from utils_parsing import parse_rubric_scores
from ui_survey import render_post_study_survey


def render_progress_message(session: str, step: str):
    if session == "Session 1":
        if step == "write_final":
            st.info("Current step: write your essay and save your final draft.")
        elif step == "coach":
            st.info("Current step: your final draft is saved. Next, use the AI Coach.")
        elif step == "reflection":
            st.info("Current step: submit your reflection to continue.")
        elif step == "revision":
            st.success("Reflection complete. Revision Check is now unlocked.")
        elif step == "complete":
            st.success(
                "Session 1 is complete. Session 2 is now unlocked. "
                "You may continue now or return later using the same participant code."
            )

    elif session == "Session 2":
        if step == "write_final":
            st.info("Current step: write your Session 2 essay and save your final draft.")
        elif step == "complete":
            st.success("Session 2 is complete. You may now complete the post-study survey.")


def render_revision_check(student, session, prompt_id, prompt_text, model):
    st.divider()
    st.subheader("Revision Check")
    st.caption("Paste your revised paragraph or revised version. This is only used in Session 1.")

    # If revision was already completed, keep showing the result
    if st.session_state.get("hold_on_session1"):
        scores = st.session_state.get("revision_scores")
        feedback = st.session_state.get("revision_feedback", "")

        if scores:
            st.info(
                f"Estimated revision score: "
                f"{scores['total_score']}/20 ({scores['percentage']}%)"
            )

        if feedback:
            with st.expander("View revision feedback", expanded=True):
                st.write(feedback)

        st.success("Session 1 is complete. Session 2 is now unlocked.")

        if st.button("Continue to Session 2"):
            st.session_state["hold_on_session1"] = False
            st.session_state["revision_feedback"] = ""
            st.session_state["revision_scores"] = None
            st.rerun()

        return

    step = get_student_step(student, session, prompt_id)

    if step == "write_final":
        st.info("Save your final draft first to continue.")
        return

    if step == "coach":
        st.info("Use the AI Coach first to unlock the next step.")
        return

    if step == "reflection":
        st.info("Submit your reflection to unlock Revision Check.")
        return

    revised = st.text_area(
        "Revised text",
        height=150,
        key="revision_text",
        placeholder="Paste your revision here...",
    )

    if st.button("Check My Revision"):
        if db.wc(revised) < 10:
            st.error("Paste a meaningful revision.")
            return

        check_prompt = prompts.make_revision_check_prompt(
            original_essay=st.session_state.essay_text,
            revised_text=revised,
            prompt_text=prompt_text,
        )

        with st.spinner("Checking revision..."):
            try:
                resp, lat = llm.call_ollama_chat(
                    model,
                    prompts.SCORER_SYSTEM,
                    check_prompt,
                    num_predict=300,
                )
            except requests.RequestException as e:
                st.error(f"Ollama call failed: {e}")
                return

        db.insert_revision_check(
            interaction_id=st.session_state.last_interaction_id,
            student_code=student,
            session_label=session,
            prompt_id=prompt_id,
            revised_text=revised,
            check_prompt=check_prompt,
            check_response=resp,
            latency_ms=lat,
        )

        scores = parse_rubric_scores(resp)

        if all(scores.values()):
            db.insert_rubric_score(
                interaction_id=st.session_state.last_interaction_id,
                student_code=student,
                session_label=session,
                prompt_id=prompt_id,
                score_type="revision_check",
                thesis_clarity=int(scores["thesis_clarity"]),
                argument_development=int(scores["argument_development"]),
                structure_organization=int(scores["structure_organization"]),
                language_precision=int(scores["language_precision"]),
                total_score=int(scores["total_score"]),
                percentage=float(scores["percentage"]),
            )

        st.session_state["revision_feedback"] = resp or ""
        st.session_state["revision_scores"] = scores
        st.session_state["hold_on_session1"] = True
        st.rerun()

def render_coach_panel(student, session, prompt_id, prompt_text, model):
    st.subheader("AI Coach (Unified)")

    def run_coach():
        essay = st.session_state.essay_text.strip()

        if db.wc(essay) < config.MIN_COACH_WORDS:
            st.error("Write more first.")
            return

        coach_prompt = prompts.make_unified_coach_prompt(essay, prompt_text)
        excerpt = (essay[:240] + "…") if len(essay) > 240 else essay

        with st.spinner("Coach is thinking..."):
            try:
                resp, lat = llm.call_ollama_chat(
                    model,
                    prompts.COACH_SYSTEM,
                    coach_prompt,
                    num_predict=800,
                )
            except requests.RequestException as e:
                st.error(f"Ollama call failed: {e}")
                return

        if not resp:
            st.error("Empty response from model.")
            return

        interaction_id = db.insert_coach_interaction(
            student_code=student,
            session_label=session,
            prompt_id=prompt_id,
            essay_excerpt=excerpt,
            coach_prompt=coach_prompt,
            coach_response=resp,
            latency_ms=lat,
        )

        st.session_state.last_interaction_id = interaction_id
        st.session_state.last_coach_response = resp
        st.session_state.await_reflection = session == "Session 1"
        st.rerun()

    if st.button("Coach Me"):
        run_coach()

    if st.session_state.last_coach_response:
        with st.expander("Coach feedback", expanded=True):
            st.write(st.session_state.last_coach_response)

    if session == "Session 1" and st.session_state.await_reflection:
        st.warning("Reflection required before Revision Check is unlocked.")

        with st.form("reflection_form"):
            refl = st.text_area(
                "Reflection (required): What will you change first, and why?",
                height=120,
                key="reflection_text",
            )

            submit = st.form_submit_button("Submit Reflection")

            if submit:
                if len(refl.strip().split()) < config.REFLECTION_MIN_WORDS:
                    st.error("Write a short reflection (min ~5 words).")
                else:
                    db.insert_reflection(
                        interaction_id=st.session_state.last_interaction_id,
                        student_code=student,
                        session_label=session,
                        prompt_id=prompt_id,
                        reflection=refl,
                    )
                    st.session_state.await_reflection = False
                    st.rerun()

    if session == "Session 1":
        render_revision_check(student, session, prompt_id, prompt_text, model)


def render_writing_panel(student, user_type, session, prompt_id, prompt_text, model, current_step):
    st.subheader("AI Writing Lab")
    st.info(prompt_text)

    if current_step:
        render_progress_message(session, current_step)

    latest = db.get_latest_submission(student, session, prompt_id)
    if latest:
        st.caption(f"Loaded latest saved {latest[0]} from {latest[2]}.")

    st.text_area(
        "Write your short essay (200–250 words recommended)",
        height=360,
        key="essay_text",
        placeholder="Write here...",
    )

    words = db.wc(st.session_state.essay_text)
    st.write("Word count:", words)

    with st.form("save_form"):
        save_draft = st.form_submit_button("Save Draft")
        save_final = st.form_submit_button("Save Final")

        if save_draft or save_final:
            essay = st.session_state.essay_text.strip()

            if db.wc(essay) < config.MIN_SAVE_WORDS:
                st.error("Too short to save.")
            else:
                version = "draft" if save_draft else "final"
                saved_wc = db.insert_submission(student, session, prompt_id, version, essay)

                st.session_state["last_save_message"] = f"{version.title()} saved. Words: {saved_wc}"

                if save_final and session in ["Session 1", "Session 2"]:
                    score_type = "baseline_final" if session == "Session 1" else "session2_final"

                    score_resp, scores = run_auto_score(
                        student=student,
                        session=session,
                        prompt_id=prompt_id,
                        prompt_text=prompt_text,
                        essay=essay,
                        model=model,
                        score_type=score_type,
                    )

                    st.session_state["last_rubric_feedback"] = score_resp or ""
                    st.session_state["last_rubric_scores"] = scores
                else:
                    st.session_state["last_rubric_feedback"] = ""
                    st.session_state["last_rubric_scores"] = None

                st.rerun()

    if st.session_state.get("last_save_message"):
        st.success(st.session_state["last_save_message"])

    scores = st.session_state.get("last_rubric_scores")
    feedback = st.session_state.get("last_rubric_feedback", "")

    if scores:
        st.info(
            f"Estimated formative rubric score: "
            f"{scores['total_score']}/20 ({scores['percentage']}%)"
        )

        with st.expander("View rubric feedback", expanded=True):
            st.write(feedback)

    if session == "Teacher Evaluation":
        st.divider()
        render_post_study_survey(student, user_type)


def render_session(ctx, stage):
    student = ctx["student_code"]
    user_type = ctx["user_type"]
    prompt_id = ctx["prompt_id"]
    prompt_text = ctx["prompt_text"]
    model = ctx["model"] or config.DEFAULT_MODEL

    session = "Session 1" if stage == "session1" else "Session 2"

    current_step = None
    if session in ["Session 1", "Session 2"]:
        current_step = sync_session_progress(student, session, prompt_id)

    with st.sidebar:
        st.divider()
        st.subheader("Current Session")
        st.info(session)

    current_key = f"{student}|{session}|{prompt_id}"

    if st.session_state.loaded_key != current_key:
        latest = db.get_latest_submission(student, session, prompt_id)

        if latest:
            _version, text, _created_at = latest
            st.session_state.essay_text = text
        else:
            st.session_state.essay_text = ""

        st.session_state.loaded_key = current_key
        st.session_state.await_reflection = False
        st.session_state.last_interaction_id = None
        st.session_state.last_coach_response = ""
        st.session_state.revision_feedback = ""
        st.session_state.revision_complete = False
        st.session_state.last_rubric_feedback = ""
        st.session_state.last_rubric_scores = None
        st.session_state.last_save_message = ""

    if session == "Session 1":
        col1, col2 = st.columns([1.2, 1])

        with col1:
            render_writing_panel(
                student,
                user_type,
                session,
                prompt_id,
                prompt_text,
                model,
                current_step,
            )

        with col2:
            render_coach_panel(student, session, prompt_id, prompt_text, model)

    else:
        render_writing_panel(
            student,
            user_type,
            session,
            prompt_id,
            prompt_text,
            model,
            current_step,
        )