import streamlit as st
import db


def render_post_study_survey(student_code: str, user_type: str):
    st.subheader("Post-Study Survey")

    scale = [
        "Strongly disagree",
        "Disagree",
        "Neutral",
        "Agree",
        "Strongly agree",
    ]

    with st.form("post_study_survey_form"):
        clarity_of_instructions = st.selectbox(
            "The instructions provided by the system were clear.",
            scale,
        )

        feedback_helpful = st.selectbox(
            "The AI feedback was clear and useful.",
            scale,
        )

        rubric_helpful = st.selectbox(
            "The rubric-based scoring was helpful.",
            scale,
        )

        learning_support = st.selectbox(
            "The system supports academic writing development.",
            scale,
        )

        if user_type == "student":
            ease_of_use = st.selectbox(
                "The AI Writing Lab was easy to use.",
                scale,
            )

            future_use = st.selectbox(
                "I would use a system like this again.",
                scale,
            )

            reflection_helpful = st.selectbox(
                "The reflection step helped me think about how to improve my writing.",
                scale,
            )

            writing_improved = st.selectbox(
                "I feel my writing improved during the study.",
                scale,
            )

            responsible_ai_learning = st.selectbox(
                "The system encouraged me to use AI as a learning tool rather than as a replacement for my own work.",
                scale,
            )

            teaching_value = ""
            integration_feasible = ""

        else:
            ease_of_use = st.selectbox(
                "The AI Writing Lab interface would be easy for students to use.",
                scale,
            )

            future_use = st.selectbox(
                "I would consider using a system like this to support student learning.",
                scale,
            )

            reflection_helpful = st.selectbox(
                "The reflection step would help students think more carefully about how to improve their writing.",
                scale,
            )

            writing_improved = st.selectbox(
                "This system could help improve students' academic writing over time.",
                scale,
            )

            responsible_ai_learning = st.selectbox(
                "The system encourages students to use AI as a learning support rather than as a replacement for their own work.",
                scale,
            )

            teaching_value = st.selectbox(
                "This system could be pedagogically valuable for supporting student learning.",
                scale,
            )

            integration_feasible = st.selectbox(
                "A tool like this could be realistically integrated into higher education teaching practice.",
                scale,
            )

        most_helpful_aspect = st.text_area(
            "What aspect of the system was most useful?"
        )

        concerns = st.text_area(
            "What concerns do you have about this tool?"
        )

        suggested_improvements = st.text_area(
            "What improvements would you suggest?"
        )

        submitted = st.form_submit_button("Submit Survey")

        if submitted:
            db.insert_post_study_survey(
                student_code=student_code,
                user_type=user_type,
                ease_of_use=ease_of_use,
                clarity_of_instructions=clarity_of_instructions,
                feedback_helpful=feedback_helpful,
                rubric_helpful=rubric_helpful,
                learning_support=learning_support,
                future_use=future_use,
                reflection_helpful=reflection_helpful,
                writing_improved=writing_improved,
                responsible_ai_learning=responsible_ai_learning,
                teaching_value=teaching_value,
                integration_feasible=integration_feasible,
                most_helpful_aspect=most_helpful_aspect,
                concerns=concerns,
                suggested_improvements=suggested_improvements,
            )
            st.success("Survey submitted. Thank you.")