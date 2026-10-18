import streamlit as st


def ensure_state():
    st.session_state.setdefault("await_reflection", False)
    st.session_state.setdefault("last_interaction_id", None)
    st.session_state.setdefault("last_coach_response", "")
    st.session_state.setdefault("essay_text", "")
    st.session_state.setdefault("loaded_key", None)
    st.session_state.setdefault("reflection_text", "")
    st.session_state.setdefault("revision_text", "")

    st.session_state.setdefault("revision_feedback", "")
    st.session_state.setdefault("revision_scores", None)
    st.session_state.setdefault("hold_on_session1", False)

    st.session_state.setdefault("last_rubric_feedback", "")
    st.session_state.setdefault("last_rubric_scores", None)
    st.session_state.setdefault("last_save_message", "")