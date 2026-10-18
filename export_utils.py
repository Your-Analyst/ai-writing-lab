import os
import json
import time
import csv
from typing import Dict, Any, List

from config import EXPORT_DIR
from db import fetch_all
import config, db


TABLES = [
    "submissions",
    "coach_interactions",
    "reflections",
    "revision_checks",
    "rubric_scores",
    "participant_consent",
    "data_protection_agreement",
    "post_study_survey",
]


def export_json() -> str:
    os.makedirs(EXPORT_DIR, exist_ok=True)

    payload: Dict[str, Any] = {}

    for table in TABLES:
        payload[table] = fetch_all(table)

    fname = os.path.join(EXPORT_DIR, f"export_{int(time.time())}.json")

    with open(fname, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    return fname


def export_csv() -> str:
    os.makedirs(EXPORT_DIR, exist_ok=True)

    timestamp = int(time.time())
    export_folder = os.path.join(EXPORT_DIR, f"csv_export_{timestamp}")
    os.makedirs(export_folder, exist_ok=True)

    for table in TABLES:
        rows = fetch_all(table)

        if not rows:
            continue

        csv_path = os.path.join(export_folder, f"{table}.csv")

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            for row in rows:
                writer.writerow(row)

    return export_folder


def _build_improvement_rows() -> List[dict]:
    rubric = fetch_all("rubric_scores")

    data = {}

    for row in rubric:
        (
            _id,
            created_at,
            interaction_id,
            student_code,
            session_label,
            prompt_id,
            score_type,
            thesis,
            argument,
            structure,
            language,
            total,
            percentage,
        ) = row

        key = (student_code, prompt_id)

        if key not in data:
            data[key] = {
                "student_code": student_code,
                "prompt_id": prompt_id,

                "baseline_score": None,
                "baseline_percentage": None,
                "baseline_thesis": None,
                "baseline_argument": None,
                "baseline_structure": None,
                "baseline_language": None,

                "revision_score": None,
                "revision_percentage": None,
                "revision_thesis": None,
                "revision_argument": None,
                "revision_structure": None,
                "revision_language": None,

                "session2_score": None,
                "session2_percentage": None,
                "session2_thesis": None,
                "session2_argument": None,
                "session2_structure": None,
                "session2_language": None,
            }

        if score_type == "baseline_final":
            data[key]["baseline_score"] = total
            data[key]["baseline_percentage"] = percentage
            data[key]["baseline_thesis"] = thesis
            data[key]["baseline_argument"] = argument
            data[key]["baseline_structure"] = structure
            data[key]["baseline_language"] = language

        elif score_type == "revision_check":
            data[key]["revision_score"] = total
            data[key]["revision_percentage"] = percentage
            data[key]["revision_thesis"] = thesis
            data[key]["revision_argument"] = argument
            data[key]["revision_structure"] = structure
            data[key]["revision_language"] = language

        elif score_type == "session2_final":
            data[key]["session2_score"] = total
            data[key]["session2_percentage"] = percentage
            data[key]["session2_thesis"] = thesis
            data[key]["session2_argument"] = argument
            data[key]["session2_structure"] = structure
            data[key]["session2_language"] = language

    rows = []

    for entry in data.values():
        baseline = entry["baseline_score"]
        revision = entry["revision_score"]
        session2 = entry["session2_score"]

        baseline_pct = entry["baseline_percentage"]
        revision_pct = entry["revision_percentage"]
        session2_pct = entry["session2_percentage"]

        immediate_improvement = None
        retained_improvement = None
        transfer_gap = None

        immediate_improvement_pct = None
        retained_improvement_pct = None
        transfer_gap_pct = None

        thesis_immediate = None
        argument_immediate = None
        structure_immediate = None
        language_immediate = None

        thesis_retained = None
        argument_retained = None
        structure_retained = None
        language_retained = None

        if baseline is not None and revision is not None:
            immediate_improvement = revision - baseline
        if baseline is not None and session2 is not None:
            retained_improvement = session2 - baseline
        if revision is not None and session2 is not None:
            transfer_gap = session2 - revision

        if baseline_pct is not None and revision_pct is not None:
            immediate_improvement_pct = revision_pct - baseline_pct
        if baseline_pct is not None and session2_pct is not None:
            retained_improvement_pct = session2_pct - baseline_pct
        if revision_pct is not None and session2_pct is not None:
            transfer_gap_pct = session2_pct - revision_pct

        if entry["baseline_thesis"] is not None and entry["revision_thesis"] is not None:
            thesis_immediate = entry["revision_thesis"] - entry["baseline_thesis"]
        if entry["baseline_argument"] is not None and entry["revision_argument"] is not None:
            argument_immediate = entry["revision_argument"] - entry["baseline_argument"]
        if entry["baseline_structure"] is not None and entry["revision_structure"] is not None:
            structure_immediate = entry["revision_structure"] - entry["baseline_structure"]
        if entry["baseline_language"] is not None and entry["revision_language"] is not None:
            language_immediate = entry["revision_language"] - entry["baseline_language"]

        if entry["baseline_thesis"] is not None and entry["session2_thesis"] is not None:
            thesis_retained = entry["session2_thesis"] - entry["baseline_thesis"]
        if entry["baseline_argument"] is not None and entry["session2_argument"] is not None:
            argument_retained = entry["session2_argument"] - entry["baseline_argument"]
        if entry["baseline_structure"] is not None and entry["session2_structure"] is not None:
            structure_retained = entry["session2_structure"] - entry["baseline_structure"]
        if entry["baseline_language"] is not None and entry["session2_language"] is not None:
            language_retained = entry["session2_language"] - entry["baseline_language"]

        rows.append({
            "student_code": entry["student_code"],
            "prompt_id": entry["prompt_id"],

            "baseline_score": baseline,
            "revision_score": revision,
            "session2_score": session2,

            "baseline_percentage": baseline_pct,
            "revision_percentage": revision_pct,
            "session2_percentage": session2_pct,

            "immediate_improvement": immediate_improvement,
            "retained_improvement": retained_improvement,
            "transfer_gap": transfer_gap,

            "immediate_improvement_pct": immediate_improvement_pct,
            "retained_improvement_pct": retained_improvement_pct,
            "transfer_gap_pct": transfer_gap_pct,

            "baseline_thesis": entry["baseline_thesis"],
            "baseline_argument": entry["baseline_argument"],
            "baseline_structure": entry["baseline_structure"],
            "baseline_language": entry["baseline_language"],

            "revision_thesis": entry["revision_thesis"],
            "revision_argument": entry["revision_argument"],
            "revision_structure": entry["revision_structure"],
            "revision_language": entry["revision_language"],

            "session2_thesis": entry["session2_thesis"],
            "session2_argument": entry["session2_argument"],
            "session2_structure": entry["session2_structure"],
            "session2_language": entry["session2_language"],

            "thesis_immediate_improvement": thesis_immediate,
            "argument_immediate_improvement": argument_immediate,
            "structure_immediate_improvement": structure_immediate,
            "language_immediate_improvement": language_immediate,

            "thesis_retained_improvement": thesis_retained,
            "argument_retained_improvement": argument_retained,
            "structure_retained_improvement": structure_retained,
            "language_retained_improvement": language_retained,
        })

    return rows

def export_improvement_dataset():
    os.makedirs(config.EXPORT_DIR, exist_ok=True)
    out_path = os.path.join(config.EXPORT_DIR, "improvement_dataset.csv")

    with db.connect() as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT
            rs.student_code,
            rs.prompt_id,
            rs.score_type,
            rs.total_score,
            rs.percentage
        FROM rubric_scores rs
        INNER JOIN (
            SELECT student_code, prompt_id, score_type, MAX(id) AS max_id
            FROM rubric_scores
            GROUP BY student_code, prompt_id, score_type
        ) latest
            ON rs.id = latest.max_id
        ORDER BY rs.student_code, rs.prompt_id, rs.score_type
        """)
        rows = cur.fetchall()

    students = {}

    for student_code, prompt_id, score_type, total_score, percentage in rows:
        key = (student_code, prompt_id)

        if key not in students:
            students[key] = {
                "student_code": student_code,
                "prompt_id": prompt_id,
                "baseline_score": "",
                "baseline_percentage": "",
                "revision_score": "",
                "revision_percentage": "",
                "session2_score": "",
                "session2_percentage": "",
            }

        if score_type == "baseline_final":
            students[key]["baseline_score"] = total_score
            students[key]["baseline_percentage"] = percentage

        elif score_type == "revision_check":
            students[key]["revision_score"] = total_score
            students[key]["revision_percentage"] = percentage

        elif score_type == "session2_final":
            students[key]["session2_score"] = total_score
            students[key]["session2_percentage"] = percentage

    output_rows = []

    for _, row in students.items():
        baseline = row["baseline_score"]
        revision = row["revision_score"]
        session2 = row["session2_score"]

        immediate_improvement = ""
        retained_improvement = ""
        transfer_gap = ""

        if baseline != "" and revision != "":
            immediate_improvement = revision - baseline

        if baseline != "" and session2 != "":
            retained_improvement = session2 - baseline

        if revision != "" and session2 != "":
            transfer_gap = session2 - revision

        output_rows.append({
            "student_code": row["student_code"],
            "prompt_id": row["prompt_id"],
            "baseline_score": row["baseline_score"],
            "revision_score": row["revision_score"],
            "session2_score": row["session2_score"],
            "baseline_percentage": row["baseline_percentage"],
            "revision_percentage": row["revision_percentage"],
            "session2_percentage": row["session2_percentage"],
            "immediate_improvement": immediate_improvement,
            "retained_improvement": retained_improvement,
            "transfer_gap": transfer_gap,
        })

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "student_code",
                "prompt_id",
                "baseline_score",
                "revision_score",
                "session2_score",
                "baseline_percentage",
                "revision_percentage",
                "session2_percentage",
                "immediate_improvement",
                "retained_improvement",
                "transfer_gap",
            ],
        )
        writer.writeheader()
        writer.writerows(output_rows)

    return out_path


def export_summary_metrics() -> str:
    os.makedirs(EXPORT_DIR, exist_ok=True)

    rows = _build_improvement_rows()

    def avg(values):
        vals = [v for v in values if v is not None]
        return round(sum(vals) / len(vals), 2) if vals else None

    summary = [
        {
            "metric": "n_students",
            "value": len(rows),
        },
        {
            "metric": "mean_baseline_score",
            "value": avg([r["baseline_score"] for r in rows]),
        },
        {
            "metric": "mean_revision_score",
            "value": avg([r["revision_score"] for r in rows]),
        },
        {
            "metric": "mean_session2_score",
            "value": avg([r["session2_score"] for r in rows]),
        },
        {
            "metric": "mean_immediate_improvement",
            "value": avg([r["immediate_improvement"] for r in rows]),
        },
        {
            "metric": "mean_retained_improvement",
            "value": avg([r["retained_improvement"] for r in rows]),
        },
        {
            "metric": "mean_transfer_gap",
            "value": avg([r["transfer_gap"] for r in rows]),
        },
        {
            "metric": "mean_baseline_percentage",
            "value": avg([r["baseline_percentage"] for r in rows]),
        },
        {
            "metric": "mean_revision_percentage",
            "value": avg([r["revision_percentage"] for r in rows]),
        },
        {
            "metric": "mean_session2_percentage",
            "value": avg([r["session2_percentage"] for r in rows]),
        },
        {
            "metric": "mean_immediate_improvement_pct",
            "value": avg([r["immediate_improvement_pct"] for r in rows]),
        },
        {
            "metric": "mean_retained_improvement_pct",
            "value": avg([r["retained_improvement_pct"] for r in rows]),
        },
        {
            "metric": "mean_thesis_immediate_improvement",
            "value": avg([r["thesis_immediate_improvement"] for r in rows]),
        },
        {
            "metric": "mean_argument_immediate_improvement",
            "value": avg([r["argument_immediate_improvement"] for r in rows]),
        },
        {
            "metric": "mean_structure_immediate_improvement",
            "value": avg([r["structure_immediate_improvement"] for r in rows]),
        },
        {
            "metric": "mean_language_immediate_improvement",
            "value": avg([r["language_immediate_improvement"] for r in rows]),
        },
        {
            "metric": "mean_thesis_retained_improvement",
            "value": avg([r["thesis_retained_improvement"] for r in rows]),
        },
        {
            "metric": "mean_argument_retained_improvement",
            "value": avg([r["argument_retained_improvement"] for r in rows]),
        },
        {
            "metric": "mean_structure_retained_improvement",
            "value": avg([r["structure_retained_improvement"] for r in rows]),
        },
        {
            "metric": "mean_language_retained_improvement",
            "value": avg([r["language_retained_improvement"] for r in rows]),
        },
    ]

    fname = os.path.join(
        EXPORT_DIR,
        f"summary_metrics_{int(time.time())}.csv"
    )

    with open(fname, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "value"])
        writer.writeheader()
        writer.writerows(summary)

    return fname


def export_category_improvement_dataset() -> str:
    os.makedirs(EXPORT_DIR, exist_ok=True)

    rows = _build_improvement_rows()

    fname = os.path.join(
        EXPORT_DIR,
        f"category_improvement_dataset_{int(time.time())}.csv"
    )

    fieldnames = [
        "student_code",
        "prompt_id",
        "thesis_immediate_improvement",
        "argument_immediate_improvement",
        "structure_immediate_improvement",
        "language_immediate_improvement",
        "thesis_retained_improvement",
        "argument_retained_improvement",
        "structure_retained_improvement",
        "language_retained_improvement",
    ]

    with open(fname, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({
                "student_code": r["student_code"],
                "prompt_id": r["prompt_id"],
                "thesis_immediate_improvement": r["thesis_immediate_improvement"],
                "argument_immediate_improvement": r["argument_immediate_improvement"],
                "structure_immediate_improvement": r["structure_immediate_improvement"],
                "language_immediate_improvement": r["language_immediate_improvement"],
                "thesis_retained_improvement": r["thesis_retained_improvement"],
                "argument_retained_improvement": r["argument_retained_improvement"],
                "structure_retained_improvement": r["structure_retained_improvement"],
                "language_retained_improvement": r["language_retained_improvement"],
            })

    return fname
