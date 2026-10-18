import requests
import streamlit as st

import db
import llm
import prompts
from utils_parsing import parse_rubric_scores


def run_auto_score(student, session, prompt_id, prompt_text, essay, model, score_type):
    score_prompt = prompts.make_rubric_score_prompt(essay, prompt_text)

    try:
        resp, _lat = llm.call_ollama_chat(
            model,
            prompts.SCORER_SYSTEM,
            score_prompt,
            num_predict=260,
        )
    except requests.RequestException as e:
        st.error(f"Rubric scoring failed: {e}")
        return None, None

    scores = parse_rubric_scores(resp)

    if all(scores.values()):
        db.insert_rubric_score(
            interaction_id=None,
            student_code=student,
            session_label=session,
            prompt_id=prompt_id,
            score_type=score_type,
            thesis_clarity=int(scores["thesis_clarity"]),
            argument_development=int(scores["argument_development"]),
            structure_organization=int(scores["structure_organization"]),
            language_precision=int(scores["language_precision"]),
            total_score=int(scores["total_score"]),
            percentage=float(scores["percentage"]),
        )

    return resp, scores