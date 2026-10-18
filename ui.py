import streamlit as st
import config
import db

from ui_sidebar import sidebar
from ui_consent import render_participation_consent, render_data_protection
from ui_survey import render_post_study_survey
from ui_dashboard import render_researcher_dashboard
from ui_session import render_session

from utils_state import ensure_state
from service_progress import determine_stage

from export_report import build_student_report


@st.cache_resource
def init_once():
    db.init_db()


def render():
    st.set_page_config(page_title=config.APP_TITLE, layout="wide")

    init_once()
    ensure_state()

    st.title(config.APP_TITLE)

    ctx = sidebar()

    student = ctx["student_code"]
    user_type = ctx["user_type"]
    researcher_mode = ctx["researcher_mode"]

    if researcher_mode:
        render_researcher_dashboard()
        return

    if not student or len(student) < 3:
        st.warning("Enter a Student Code to begin.")
        return

    stage = determine_stage(student, user_type)

    if st.session_state.get("hold_on_session1"):
        stage = "session1"

    if stage == "consent":
        render_participation_consent(student, user_type)
        return

    if stage == "privacy":
        render_data_protection(student)
        return

    if stage == "survey":
        st.success("Both writing sessions are complete. Please complete the post-study survey.")
        render_post_study_survey(student, user_type)
        return

    if stage == "complete":
        st.success("This participant has completed the study. Thank you.")
        return

    render_session(ctx, stage)