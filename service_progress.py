import streamlit as st
import db


def determine_stage(student_code: str, user_type: str) -> str:
    consent = db.get_participant_consent(student_code)
    if not consent or consent[0] != 1:
        return "consent"

    privacy = db.get_data_protection_agreement(student_code)
    if not privacy or privacy[0] != 1:
        return "privacy"

    session1_final = db.has_any_final_submission(student_code, "Session 1")
    session1_reflection = db.has_reflection(student_code, "Session 1")
    session1_revision = db.has_revision_check(student_code, "Session 1")

    if not (session1_final and session1_reflection and session1_revision):
        return "session1"

    session2_final = db.has_any_final_submission(student_code, "Session 2")
    if not session2_final:
        return "session2"

    survey_done = db.has_survey(student_code)
    if not survey_done:
        return "survey"

    return "complete"


def get_student_step(student: str, session: str, prompt_id: str) -> str:
    if session == "Session 1":
        final_done = db.has_final_submission_for_prompt(student, session, prompt_id)
        coach_done = db.has_coach_interaction(student, session, prompt_id)
        reflection_done = db.has_reflection_for_prompt(student, session, prompt_id)
        revision_done = db.has_revision_check_for_prompt(student, session, prompt_id)

        if not final_done:
            return "write_final"
        if not coach_done:
            return "coach"
        if not reflection_done:
            return "reflection"
        if not revision_done:
            return "revision"
        return "complete"

    if session == "Session 2":
        final_done = db.has_final_submission_for_prompt(student, session, prompt_id)
        return "complete" if final_done else "write_final"

    return "write_final"


def sync_session_progress(student: str, session: str, prompt_id: str):
    step = get_student_step(student, session, prompt_id)

    st.session_state.last_interaction_id = db.get_last_coach_interaction_id(student, session, prompt_id)
    st.session_state.last_coach_response = db.get_last_coach_response(student, session, prompt_id)
    st.session_state.await_reflection = session == "Session 1" and step == "reflection"

    return step