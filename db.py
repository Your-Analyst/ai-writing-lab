import sqlite3
import os
import shutil
from datetime import datetime
from typing import List, Optional, Tuple

from config import DB_PATH


def now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def wc(text: str) -> int:
    return len([w for w in text.strip().split() if w])


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            student_code TEXT NOT NULL,
            session_label TEXT NOT NULL,
            prompt_id TEXT NOT NULL,
            version TEXT NOT NULL,
            word_count INTEGER NOT NULL,
            text TEXT NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS coach_interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            student_code TEXT NOT NULL,
            session_label TEXT NOT NULL,
            prompt_id TEXT NOT NULL,
            essay_excerpt TEXT NOT NULL,
            coach_prompt TEXT NOT NULL,
            coach_response TEXT NOT NULL,
            latency_ms INTEGER NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS reflections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            interaction_id INTEGER NOT NULL,
            student_code TEXT NOT NULL,
            session_label TEXT NOT NULL,
            prompt_id TEXT NOT NULL,
            reflection TEXT NOT NULL,
            FOREIGN KEY (interaction_id) REFERENCES coach_interactions(id)
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS revision_checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            interaction_id INTEGER NOT NULL,
            student_code TEXT NOT NULL,
            session_label TEXT NOT NULL,
            prompt_id TEXT NOT NULL,
            revised_text TEXT NOT NULL,
            check_prompt TEXT NOT NULL,
            check_response TEXT NOT NULL,
            latency_ms INTEGER NOT NULL,
            FOREIGN KEY (interaction_id) REFERENCES coach_interactions(id)
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS rubric_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            interaction_id INTEGER,
            student_code TEXT NOT NULL,
            session_label TEXT NOT NULL,
            prompt_id TEXT NOT NULL,
            score_type TEXT NOT NULL,
            thesis_clarity INTEGER,
            argument_development INTEGER,
            structure_organization INTEGER,
            language_precision INTEGER,
            total_score INTEGER,
            percentage REAL,
            FOREIGN KEY (interaction_id) REFERENCES coach_interactions(id)
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS participant_consent (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            student_code TEXT NOT NULL UNIQUE,
            participant_name TEXT,
            user_type TEXT NOT NULL,
            consent_given INTEGER NOT NULL,
            consent_date TEXT NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS data_protection_agreement (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            student_code TEXT NOT NULL UNIQUE,
            agreement_given INTEGER NOT NULL,
            agreement_date TEXT NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS post_study_survey (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            student_code TEXT NOT NULL,
            user_type TEXT NOT NULL,
            ease_of_use TEXT,
            clarity_of_instructions TEXT,
            feedback_helpful TEXT,
            rubric_helpful TEXT,
            learning_support TEXT,
            future_use TEXT,
            reflection_helpful TEXT,
            writing_improved TEXT,
            responsible_ai_learning TEXT,
            teaching_value TEXT,
            integration_feasible TEXT,
            most_helpful_aspect TEXT,
            concerns TEXT,
            suggested_improvements TEXT
        )
        """)


def insert_submission(
    student_code: str,
    session_label: str,
    prompt_id: str,
    version: str,
    text: str
) -> int:
    text = text.strip()
    words = wc(text)

    with connect() as conn:
        conn.execute("""
        INSERT INTO submissions
        (created_at, student_code, session_label, prompt_id, version, word_count, text)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (now_iso(), student_code, session_label, prompt_id, version, words, text))

    return words


def insert_coach_interaction(
    student_code: str,
    session_label: str,
    prompt_id: str,
    essay_excerpt: str,
    coach_prompt: str,
    coach_response: str,
    latency_ms: int
) -> int:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO coach_interactions
        (created_at, student_code, session_label, prompt_id, essay_excerpt,
         coach_prompt, coach_response, latency_ms)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now_iso(),
            student_code,
            session_label,
            prompt_id,
            essay_excerpt,
            coach_prompt,
            coach_response,
            int(latency_ms),
        ))
        return int(cur.lastrowid)


def insert_reflection(
    interaction_id: int,
    student_code: str,
    session_label: str,
    prompt_id: str,
    reflection: str
) -> None:
    reflection = reflection.strip()

    with connect() as conn:
        conn.execute("""
        INSERT INTO reflections
        (created_at, interaction_id, student_code, session_label, prompt_id, reflection)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            now_iso(),
            int(interaction_id),
            student_code,
            session_label,
            prompt_id,
            reflection,
        ))


def insert_revision_check(
    interaction_id: int,
    student_code: str,
    session_label: str,
    prompt_id: str,
    revised_text: str,
    check_prompt: str,
    check_response: str,
    latency_ms: int
) -> None:
    revised_text = revised_text.strip()

    with connect() as conn:
        conn.execute("""
        INSERT INTO revision_checks
        (created_at, interaction_id, student_code, session_label, prompt_id,
         revised_text, check_prompt, check_response, latency_ms)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now_iso(),
            int(interaction_id),
            student_code,
            session_label,
            prompt_id,
            revised_text,
            check_prompt,
            check_response,
            int(latency_ms),
        ))


def insert_rubric_score(
    interaction_id: Optional[int],
    student_code: str,
    session_label: str,
    prompt_id: str,
    score_type: str,
    thesis_clarity: int,
    argument_development: int,
    structure_organization: int,
    language_precision: int,
    total_score: int,
    percentage: float
) -> None:
    with connect() as conn:
        conn.execute("""
        INSERT INTO rubric_scores
        (created_at, interaction_id, student_code, session_label, prompt_id,
         score_type, thesis_clarity, argument_development,
         structure_organization, language_precision, total_score, percentage)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now_iso(),
            interaction_id,
            student_code,
            session_label,
            prompt_id,
            score_type,
            thesis_clarity,
            argument_development,
            structure_organization,
            language_precision,
            total_score,
            percentage,
        ))


def upsert_participant_consent(
    student_code: str,
    participant_name: str,
    user_type: str,
    consent_given: int
) -> None:
    with connect() as conn:
        conn.execute("""
        INSERT INTO participant_consent
        (created_at, student_code, participant_name, user_type, consent_given, consent_date)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_code) DO UPDATE SET
            participant_name = excluded.participant_name,
            user_type = excluded.user_type,
            consent_given = excluded.consent_given,
            consent_date = excluded.consent_date
        """, (
            now_iso(),
            student_code,
            participant_name.strip() if participant_name else "",
            user_type,
            int(consent_given),
            now_iso(),
        ))


def upsert_data_protection_agreement(student_code: str, agreement_given: int) -> None:
    with connect() as conn:
        conn.execute("""
        INSERT INTO data_protection_agreement
        (created_at, student_code, agreement_given, agreement_date)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(student_code) DO UPDATE SET
            agreement_given = excluded.agreement_given,
            agreement_date = excluded.agreement_date
        """, (
            now_iso(),
            student_code,
            int(agreement_given),
            now_iso(),
        ))


def get_participant_consent(student_code: str) -> Optional[Tuple[int]]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT consent_given
        FROM participant_consent
        WHERE student_code = ?
        LIMIT 1
        """, (student_code,))
        return cur.fetchone()


def get_user_type(student_code: str) -> Optional[Tuple[str]]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT user_type
        FROM participant_consent
        WHERE student_code = ?
        LIMIT 1
        """, (student_code,))
        return cur.fetchone()


def get_data_protection_agreement(student_code: str) -> Optional[Tuple[int]]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT agreement_given
        FROM data_protection_agreement
        WHERE student_code = ?
        LIMIT 1
        """, (student_code,))
        return cur.fetchone()


def insert_post_study_survey(
    student_code: str,
    user_type: str,
    ease_of_use: str,
    clarity_of_instructions: str,
    feedback_helpful: str,
    rubric_helpful: str,
    learning_support: str,
    future_use: str,
    reflection_helpful: str,
    writing_improved: str,
    responsible_ai_learning: str,
    teaching_value: str,
    integration_feasible: str,
    most_helpful_aspect: str,
    concerns: str,
    suggested_improvements: str
) -> None:
    with connect() as conn:
        conn.execute("""
        INSERT INTO post_study_survey
        (created_at, student_code, user_type, ease_of_use, clarity_of_instructions,
         feedback_helpful, rubric_helpful, learning_support, future_use,
         reflection_helpful, writing_improved, responsible_ai_learning,
         teaching_value, integration_feasible, most_helpful_aspect,
         concerns, suggested_improvements)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now_iso(),
            student_code,
            user_type,
            ease_of_use,
            clarity_of_instructions,
            feedback_helpful,
            rubric_helpful,
            learning_support,
            future_use,
            reflection_helpful,
            writing_improved,
            responsible_ai_learning,
            teaching_value,
            integration_feasible,
            most_helpful_aspect,
            concerns,
            suggested_improvements,
        ))


def get_latest_submission(
    student_code: str,
    session_label: str,
    prompt_id: str
) -> Optional[Tuple[str, str, str]]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT version, text, created_at
        FROM submissions
        WHERE student_code = ? AND session_label = ? AND prompt_id = ?
        ORDER BY id DESC
        LIMIT 1
        """, (student_code, session_label, prompt_id))
        return cur.fetchone()


def has_any_final_submission(student_code: str, session_label: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM submissions
        WHERE student_code = ? AND session_label = ? AND version = 'final'
        LIMIT 1
        """, (student_code, session_label))
        return cur.fetchone() is not None


def has_reflection(student_code: str, session_label: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM reflections
        WHERE student_code = ? AND session_label = ?
        LIMIT 1
        """, (student_code, session_label))
        return cur.fetchone() is not None


def has_revision_check(student_code: str, session_label: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM revision_checks
        WHERE student_code = ? AND session_label = ?
        LIMIT 1
        """, (student_code, session_label))
        return cur.fetchone() is not None


def has_survey(student_code: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM post_study_survey
        WHERE student_code = ?
        LIMIT 1
        """, (student_code,))
        return cur.fetchone() is not None


def has_coach_interaction(student_code: str, session_label: str, prompt_id: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM coach_interactions
        WHERE student_code = ? AND session_label = ? AND prompt_id = ?
        LIMIT 1
        """, (student_code, session_label, prompt_id))
        return cur.fetchone() is not None


def has_final_submission_for_prompt(student_code: str, session_label: str, prompt_id: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM submissions
        WHERE student_code = ? AND session_label = ? AND prompt_id = ? AND version = 'final'
        LIMIT 1
        """, (student_code, session_label, prompt_id))
        return cur.fetchone() is not None


def has_reflection_for_prompt(student_code: str, session_label: str, prompt_id: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM reflections
        WHERE student_code = ? AND session_label = ? AND prompt_id = ?
        LIMIT 1
        """, (student_code, session_label, prompt_id))
        return cur.fetchone() is not None


def has_revision_check_for_prompt(student_code: str, session_label: str, prompt_id: str) -> bool:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT 1
        FROM revision_checks
        WHERE student_code = ? AND session_label = ? AND prompt_id = ?
        LIMIT 1
        """, (student_code, session_label, prompt_id))
        return cur.fetchone() is not None


def get_last_coach_interaction_id(
    student_code: str,
    session_label: str,
    prompt_id: str
) -> Optional[int]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT id
        FROM coach_interactions
        WHERE student_code = ? AND session_label = ? AND prompt_id = ?
        ORDER BY id DESC
        LIMIT 1
        """, (student_code, session_label, prompt_id))
        row = cur.fetchone()
        return int(row[0]) if row else None


def get_last_coach_response(student_code: str, session_label: str, prompt_id: str) -> str:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT coach_response
        FROM coach_interactions
        WHERE student_code = ? AND session_label = ? AND prompt_id = ?
        ORDER BY id DESC
        LIMIT 1
        """, (student_code, session_label, prompt_id))
        row = cur.fetchone()
        return row[0] if row else ""


def count_rows(table: str) -> int:
    allowed_tables = {
        "submissions",
        "coach_interactions",
        "reflections",
        "revision_checks",
        "rubric_scores",
        "participant_consent",
        "data_protection_agreement",
        "post_study_survey",
    }

    if table not in allowed_tables:
        raise ValueError(f"Invalid table name: {table}")

    with connect() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        return int(cur.fetchone()[0])


def fetch_distinct_student_codes() -> List[str]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT DISTINCT student_code
        FROM participant_consent
        ORDER BY student_code
        """)
        return [row[0] for row in cur.fetchall()]


def fetch_all(table: str) -> List[tuple]:
    allowed_tables = {
        "submissions",
        "coach_interactions",
        "reflections",
        "revision_checks",
        "rubric_scores",
        "participant_consent",
        "data_protection_agreement",
        "post_study_survey",
    }

    if table not in allowed_tables:
        raise ValueError(f"Invalid table name: {table}")

    with connect() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM {table}")
        return cur.fetchall()
    
def count_rubric_scores_by_type(score_type: str) -> int:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT COUNT(*)
        FROM rubric_scores
        WHERE score_type = ?
        """, (score_type,))
        return int(cur.fetchone()[0])

def get_all_submissions_for_student(student_code: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT session_label, prompt_id, version, text, created_at
        FROM submissions
        WHERE student_code = ?
        ORDER BY id ASC
        """, (student_code,))
        return cur.fetchall()


def get_all_coach_interactions_for_student(student_code: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT id, session_label, prompt_id, essay_excerpt, coach_response, created_at
        FROM coach_interactions
        WHERE student_code = ?
        ORDER BY id ASC
        """, (student_code,))
        return cur.fetchall()


def get_all_reflections_for_student(student_code: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT interaction_id, session_label, prompt_id, reflection, created_at
        FROM reflections
        WHERE student_code = ?
        ORDER BY id ASC
        """, (student_code,))
        return cur.fetchall()


def get_all_revision_checks_for_student(student_code: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT interaction_id, session_label, prompt_id, revised_text, check_response, created_at
        FROM revision_checks
        WHERE student_code = ?
        ORDER BY id ASC
        """, (student_code,))
        return cur.fetchall()


def get_all_rubric_scores_for_student(student_code: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT session_label, prompt_id, score_type,
               thesis_clarity, argument_development,
               structure_organization, language_precision,
               total_score, percentage, created_at
        FROM rubric_scores
        WHERE student_code = ?
        ORDER BY id ASC
        """, (student_code,))
        return cur.fetchall()

def backup_database() -> str:
    backup_dir = "backups"

    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(backup_dir, f"lab_backup_{timestamp}.db")

    shutil.copy(DB_PATH, backup_path)
    return backup_path


def reset_study_data() -> None:
    tables = [
        "submissions",
        "coach_interactions",
        "reflections",
        "revision_checks",
        "rubric_scores",
        "post_study_survey",
        "participant_consent",
        "data_protection_agreement",
    ]

    with connect() as conn:
        cur = conn.cursor()

        for table in tables:
            cur.execute(f"DELETE FROM {table}")

        conn.commit()