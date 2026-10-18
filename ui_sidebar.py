import streamlit as st

import config
import llm
from export_utils import (
    export_json,
    export_csv,
    export_improvement_dataset,
    export_summary_metrics,
    export_category_improvement_dataset,
)


def sidebar() -> dict:

    with st.sidebar:

        st.header("Session Setup")

        student_code = st.text_input(
            "Student Code (anonymous)",
            placeholder="STU001",
            key="student_code_input"
        )

        user_type = st.selectbox(
            "User Type",
            ["Student", "Teacher"],
            key="user_type_select"
        )

        prompt_id = st.selectbox(
            "Prompt",
            list(config.PROMPTS.keys()),
            format_func=lambda k: f"{k}: {config.PROMPTS[k]}",
            key="prompt_id_select"
        )

        # Default model for participants (hidden)
        model = config.DEFAULT_MODEL

        st.divider()
        st.subheader("Researcher Access")

        researcher_password = st.text_input(
            "Enter researcher password",
            type="password",
            key="researcher_password_input"
        )

        researcher_mode = bool(config.RESEARCHER_PASSWORD) and researcher_password == config.RESEARCHER_PASSWORD

        if researcher_password and not researcher_mode:
            st.error("Incorrect researcher password.")

        if researcher_mode:

            st.success("Researcher mode enabled.")

            st.divider()
            st.subheader("Model Settings")

            model = st.text_input(
                "Ollama model",
                value=config.DEFAULT_MODEL,
                key="model_input"
            )

            st.divider()
            st.subheader("System Tools")

            if st.button("Check Ollama"):
                try:
                    tags = llm.ollama_tags()
                    model_names = [m.get("name") for m in tags.get("models", [])]
                    st.success("Ollama reachable.")
                    st.write("Models:", model_names)
                except Exception as e:
                    st.error(f"Ollama check failed: {e}")

            st.divider()
            st.subheader("Export Research Data")

            if st.button("Export JSON Dataset"):
                f = export_json()
                st.success(f"JSON exported: {f}")

            if st.button("Export CSV Dataset"):
                folder = export_csv()
                st.success(f"CSV files exported to: {folder}")

            if st.button("Export Improvement Dataset"):
                file = export_improvement_dataset()
                st.success(f"Improvement dataset exported: {file}")

            if st.button("Export Summary Metrics"):
                file = export_summary_metrics()
                st.success(f"Summary metrics exported: {file}")

            if st.button("Export Category Improvement Dataset"):
                file = export_category_improvement_dataset()
                st.success(f"Category improvement dataset exported: {file}")

    return {
        "student_code": (student_code or "").strip(),
        "user_type": user_type.lower(),
        "prompt_id": prompt_id,
        "prompt_text": config.PROMPTS[prompt_id],
        "model": model.strip(),
        "researcher_mode": researcher_mode,
    }