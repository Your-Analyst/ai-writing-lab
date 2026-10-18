import csv
import streamlit as st

import db
from export_utils import export_summary_metrics
from export_report import build_student_report, build_all_student_reports


def read_summary_metrics_file(path: str):
    metrics = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                metrics[row["metric"]] = row["value"]
    except Exception:
        return {}
    return metrics


def render_researcher_dashboard():
    st.subheader("Researcher Dashboard")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Consents", db.count_rows("participant_consent"))
        st.metric("Privacy Agreements", db.count_rows("data_protection_agreement"))
        st.metric("Survey Responses", db.count_rows("post_study_survey"))

    with col2:
        st.metric("Submissions", db.count_rows("submissions"))
        st.metric("Coach Interactions", db.count_rows("coach_interactions"))
        st.metric("Reflections", db.count_rows("reflections"))

    with col3:
        st.metric("Revision Checks", db.count_rows("revision_checks"))
        st.metric("All Rubric Scores", db.count_rows("rubric_scores"))
        st.metric("Participants", len(db.fetch_distinct_student_codes()))

    st.divider()
    st.markdown("### Rubric Score Breakdown")

    r1, r2, r3 = st.columns(3)

    with r1:
        st.metric("Baseline Scores", db.count_rubric_scores_by_type("baseline_final"))

    with r2:
        st.metric("Revision Scores", db.count_rubric_scores_by_type("revision_check"))

    with r3:
        st.metric("Session 2 Scores", db.count_rubric_scores_by_type("session2_final"))

    st.divider()

    if st.button("Refresh Dashboard Metrics", key="refresh_dashboard_metrics"):
        st.rerun()

    if st.button("Generate Live Summary Metrics", key="generate_summary_metrics"):
        file = export_summary_metrics()
        st.success(f"Summary metrics generated: {file}")

        metrics = read_summary_metrics_file(file)

        if metrics:
            st.markdown("### Live Results Preview")

            s1, s2, s3 = st.columns(3)

            with s1:
                st.metric("Mean Baseline", metrics.get("mean_baseline_score", "N/A"))
                st.metric("Mean Revision", metrics.get("mean_revision_score", "N/A"))
                st.metric("Mean Session 2", metrics.get("mean_session2_score", "N/A"))

            with s2:
                st.metric("Immediate Improvement", metrics.get("mean_immediate_improvement", "N/A"))
                st.metric("Retained Improvement", metrics.get("mean_retained_improvement", "N/A"))
                st.metric("Transfer Gap", metrics.get("mean_transfer_gap", "N/A"))

            with s3:
                st.metric("Baseline %", metrics.get("mean_baseline_percentage", "N/A"))
                st.metric("Revision %", metrics.get("mean_revision_percentage", "N/A"))
                st.metric("Session 2 %", metrics.get("mean_session2_percentage", "N/A"))

            st.markdown("### Category-Level Improvement")

            c1, c2, c3, c4 = st.columns(4)

            with c1:
                st.metric("Thesis Immediate", metrics.get("mean_thesis_immediate_improvement", "N/A"))
                st.metric("Thesis Retained", metrics.get("mean_thesis_retained_improvement", "N/A"))

            with c2:
                st.metric("Argument Immediate", metrics.get("mean_argument_immediate_improvement", "N/A"))
                st.metric("Argument Retained", metrics.get("mean_argument_retained_improvement", "N/A"))

            with c3:
                st.metric("Structure Immediate", metrics.get("mean_structure_immediate_improvement", "N/A"))
                st.metric("Structure Retained", metrics.get("mean_structure_retained_improvement", "N/A"))

            with c4:
                st.metric("Language Immediate", metrics.get("mean_language_immediate_improvement", "N/A"))
                st.metric("Language Retained", metrics.get("mean_language_retained_improvement", "N/A"))

    st.divider()
    st.subheader("Participant Report Export")

    student_codes = db.fetch_distinct_student_codes()

    if student_codes:
        selected_student = st.selectbox(
            "Select Participant",
            student_codes,
            key="researcher_student_select",
        )

        if st.button("Generate Participant Report", key="generate_single_report"):
            report_path = build_student_report(selected_student)
            st.success(f"Report generated: {report_path}")

            with open(report_path, "rb") as f:
                st.download_button(
                    label="Download Participant Report",
                    data=f,
                    file_name=f"student_report_{selected_student}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key="download_single_report",
                )
    else:
        st.info("No participants available yet.")

    st.divider()
    st.subheader("Generate All Participant Reports")

    if st.button("Generate All Reports", key="generate_all_reports"):
        paths = build_all_student_reports()
        st.success(f"{len(paths)} reports generated in the exports folder.")

    st.divider()
    st.subheader("Database Safety Tools")

    if st.button("Backup Database", key="backup_database_button"):
        backup_path = db.backup_database()
        st.success(f"Database backup created: {backup_path}")

    st.warning("Reset will permanently delete ALL participant data.")

    confirm_reset = st.checkbox(
        "I understand this will delete all study data.",
        key="confirm_reset_checkbox",
    )

    if confirm_reset:
        if st.button("Reset Study Database", key="reset_database_button"):
            db.reset_study_data()
            st.success("Database cleared. All participant data removed.")
            st.rerun()