import os
from docx import Document

import config
import db


def build_student_report(student_code: str) -> str:
    os.makedirs(config.EXPORT_DIR, exist_ok=True)

    out_path = os.path.join(
        config.EXPORT_DIR,
        f"student_report_{student_code}.docx"
    )

    submissions = db.get_all_submissions_for_student(student_code)
    coach_interactions = db.get_all_coach_interactions_for_student(student_code)
    reflections = db.get_all_reflections_for_student(student_code)
    revision_checks = db.get_all_revision_checks_for_student(student_code)
    rubric_scores = db.get_all_rubric_scores_for_student(student_code)

    doc = Document()
    doc.add_heading("AI Writing Lab Study Report", level=0)

    doc.add_paragraph(f"Student Code: {student_code}")

    doc.add_heading("Submissions", level=1)
    if submissions:
        for session_label, prompt_id, version, text, created_at in submissions:
            doc.add_heading(f"{session_label} | {prompt_id} | {version}", level=2)
            doc.add_paragraph(f"Created: {created_at}")
            doc.add_paragraph(text)
    else:
        doc.add_paragraph("No submissions found.")

    doc.add_heading("AI Coach Feedback", level=1)
    if coach_interactions:
        for interaction_id, session_label, prompt_id, essay_excerpt, coach_response, created_at in coach_interactions:
            doc.add_heading(f"{session_label} | {prompt_id} | Interaction {interaction_id}", level=2)
            doc.add_paragraph(f"Created: {created_at}")
            doc.add_paragraph("Essay Excerpt:")
            doc.add_paragraph(essay_excerpt)
            doc.add_paragraph("Coach Feedback:")
            doc.add_paragraph(coach_response)
    else:
        doc.add_paragraph("No coach interactions found.")

    doc.add_heading("Reflections", level=1)
    if reflections:
        for interaction_id, session_label, prompt_id, reflection, created_at in reflections:
            doc.add_heading(f"{session_label} | {prompt_id} | Interaction {interaction_id}", level=2)
            doc.add_paragraph(f"Created: {created_at}")
            doc.add_paragraph(reflection)
    else:
        doc.add_paragraph("No reflections found.")

    doc.add_heading("Revision Checks", level=1)
    if revision_checks:
        for interaction_id, session_label, prompt_id, revised_text, check_response, created_at in revision_checks:
            doc.add_heading(f"{session_label} | {prompt_id} | Interaction {interaction_id}", level=2)
            doc.add_paragraph(f"Created: {created_at}")
            doc.add_paragraph("Revised Text:")
            doc.add_paragraph(revised_text)
            doc.add_paragraph("Revision Feedback:")
            doc.add_paragraph(check_response)
    else:
        doc.add_paragraph("No revision checks found.")

    doc.add_heading("Rubric Scores", level=1)
    if rubric_scores:
        for (
            session_label,
            prompt_id,
            score_type,
            thesis_clarity,
            argument_development,
            structure_organization,
            language_precision,
            total_score,
            percentage,
            created_at,
        ) in rubric_scores:
            doc.add_heading(f"{session_label} | {prompt_id} | {score_type}", level=2)
            doc.add_paragraph(f"Created: {created_at}")
            doc.add_paragraph(
                f"Thesis Clarity: {thesis_clarity}/5\n"
                f"Argument Development: {argument_development}/5\n"
                f"Structure & Organization: {structure_organization}/5\n"
                f"Language & Precision: {language_precision}/5\n"
                f"Total Score: {total_score}/20\n"
                f"Percentage: {percentage}%"
            )
    else:
        doc.add_paragraph("No rubric scores found.")

    doc.save(out_path)
    return out_path

def build_all_student_reports():
    import db

    student_codes = db.fetch_distinct_student_codes()

    paths = []

    for student in student_codes:
        path = build_student_report(student)
        paths.append(path)

    return paths