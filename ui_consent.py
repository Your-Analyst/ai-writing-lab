import streamlit as st
import db


def render_participation_consent(student_code: str, user_type: str):
    st.subheader("Participant Consent Form")

    if user_type == "student":
        st.write(
            """
This research investigates whether an AI-assisted writing tool can help students improve academic writing skills.

If you agree to participate, you will complete two short writing sessions using the AI Writing Lab.

Session 1 includes:
- writing a short essay
- receiving AI feedback
- completing a reflection
- revising the essay

Session 2 includes:
- writing a new short essay
- submitting the final essay
"""
        )
    else:
        st.write(
            """
This research investigates whether an AI-assisted writing tool can support academic writing development in higher education.

If you agree to participate as a teacher, you will test the AI Writing Lab interface, examine its feedback and rubric features, and complete an evaluation survey regarding its pedagogical usefulness, responsible AI use, and possible classroom value.
"""
        )

    st.write(
        """
Participation is voluntary. You may withdraw at any time without penalty.
No personal identifying information is required beyond an optional participant name and an anonymous student code.
"""
    )

    participant_name = st.text_input("Participant Name (optional)")
    consent_check = st.checkbox(
        "I have read the information above and voluntarily agree to participate in this study."
    )

    if st.button("Agree and Continue"):
        if not consent_check:
            st.error("You must agree before continuing.")
        else:
            db.upsert_participant_consent(student_code, participant_name, user_type, 1)
            st.success("Participation consent recorded.")
            st.rerun()


def render_data_protection(student_code: str):
    st.subheader("Data Protection and Privacy Agreement")

    st.write(
        """
The following anonymized data will be collected:
- student code
- essay drafts and final texts
- AI feedback responses
- reflections
- rubric scores
- timestamps and interaction logs

No personal identifying information such as email, student ID, or full name is required.

All data will be stored locally on a password-protected device and used only for academic research purposes.
You may withdraw from the study and request removal of your data before analysis.
"""
    )

    privacy_check = st.checkbox(
        "I understand and agree to the collection and use of my anonymized data for this research study."
    )

    if st.button("Accept Data Protection Terms"):
        if not privacy_check:
            st.error("You must accept the data protection terms before continuing.")
        else:
            db.upsert_data_protection_agreement(student_code, 1)
            st.success("Data protection agreement recorded.")
            st.rerun()