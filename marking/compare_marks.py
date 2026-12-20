"""Check how well the AI's rubric scores agree with human marks.

Three steps, each a subcommand:

  export   Pull the saved essays (baseline, AI-assisted revision, Session 2) out of
           lab.db, shuffle them, and hide which stage each one came from. Writes a
           marking sheet for each human marker and a separate answer key.

  rescore  Optional. Score the same essays again with the AI, using the marking
           scheme in rubric.md, the same neutral prompt for every stage, a short
           piece of evidence before each score, and several runs per essay. Shows
           how much the score of one essay moves between runs.

  compare  Read the filled-in marking sheets and report agreement between the
           markers, and between the markers and the AI (the scores saved during
           the study, plus the rescored ones if you ran rescore).

Example:

  python marking/compare_marks.py export --db lab.db --markers A B
  (each marker fills in their sheet in marking_out/)
  python marking/compare_marks.py rescore --runs 3
  python marking/compare_marks.py compare

Everything is written to marking_out/, which is in .gitignore because it holds
participant writing.
"""

import argparse
import csv
import os
import random
import re
import sqlite3
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

CATEGORIES = [
    ("thesis_clarity", "Thesis Clarity"),
    ("argument_development", "Argument Development"),
    ("structure_organization", "Structure & Organization"),
    ("language_precision", "Language & Precision"),
]
CAT_KEYS = [k for k, _ in CATEGORIES]
STAGES = ["baseline", "revision", "session2"]
SCORE_TYPE_TO_STAGE = {
    "baseline_final": "baseline",
    "revision_check": "revision",
    "session2_final": "session2",
}
DEFAULT_OUT = os.path.join(REPO, "marking_out")


# ---------------------------------------------------------------- helpers

def _read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def _to_score(value):
    """Turn a cell into an int 0-5, or None if blank or invalid."""
    if value is None:
        return None
    value = str(value).strip()
    if value == "":
        return None
    try:
        n = float(value)
    except ValueError:
        return None
    if n < 0 or n > 5:
        return None
    return n


def _total(row):
    vals = [_to_score(row.get(k)) for k in CAT_KEYS]
    if any(v is None for v in vals):
        return None
    return sum(vals)


# ---------------------------------------------------------------- export

def load_essays(db_path):
    """Latest final essay per student and prompt for Session 1 and 2, and the
    latest revision text, each with the AI score saved during the study."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    essays = {}

    for session, stage in (("Session 1", "baseline"), ("Session 2", "session2")):
        for r in conn.execute(
            """SELECT student_code, prompt_id, text FROM submissions
               WHERE session_label = ? AND version = 'final' ORDER BY id""",
            (session,),
        ):
            essays[(r["student_code"], r["prompt_id"], stage)] = {"text": r["text"]}

    for r in conn.execute(
        "SELECT student_code, prompt_id, revised_text FROM revision_checks ORDER BY id"
    ):
        essays[(r["student_code"], r["prompt_id"], "revision")] = {"text": r["revised_text"]}

    for r in conn.execute("SELECT * FROM rubric_scores ORDER BY id"):
        stage = SCORE_TYPE_TO_STAGE.get(r["score_type"])
        key = (r["student_code"], r["prompt_id"], stage)
        if stage and key in essays:
            for k in CAT_KEYS:
                essays[key]["ai_" + k] = r[k]

    conn.close()
    return essays


def cmd_export(args):
    os.makedirs(args.out, exist_ok=True)
    essays = load_essays(args.db)
    if not essays:
        sys.exit("No essays found in the database.")

    items = list(essays.items())
    rng = random.Random(args.seed)

    if args.n and args.n < len(items):
        # Keep whole students together so every stage of a student is marked.
        students = sorted({k[:2] for k, _ in items})
        rng.shuffle(students)
        chosen, count = set(), 0
        for s in students:
            if count >= args.n:
                break
            chosen.add(s)
            count += sum(1 for k, _ in items if k[:2] == s)
        items = [(k, v) for k, v in items if k[:2] in chosen]

    rng.shuffle(items)

    key_rows, sheet_rows = [], []
    for i, ((student, prompt_id, stage), e) in enumerate(items, start=1):
        essay_id = f"E{i:03d}"
        key_row = {"essay_id": essay_id, "student_code": student,
                   "prompt_id": prompt_id, "stage": stage, "text": e["text"]}
        for k in CAT_KEYS:
            key_row["ai_" + k] = e.get("ai_" + k, "")
        key_rows.append(key_row)
        sheet_rows.append({"essay_id": essay_id, "prompt_id": prompt_id, "essay": e["text"]})

    key_fields = ["essay_id", "student_code", "prompt_id", "stage"] + \
                 ["ai_" + k for k in CAT_KEYS] + ["text"]
    _write_csv(os.path.join(args.out, "answer_key.csv"), key_rows, key_fields)

    sheet_fields = ["essay_id", "prompt_id", "essay"] + CAT_KEYS + ["notes"]
    for m in args.markers:
        _write_csv(os.path.join(args.out, f"marks_{m}.csv"), sheet_rows, sheet_fields)

    by_stage = defaultdict(int)
    for r in key_rows:
        by_stage[r["stage"]] += 1
    print(f"Exported {len(key_rows)} essays "
          f"({', '.join(f'{s}: {by_stage[s]}' for s in STAGES)}).")
    print(f"Marking sheets: {', '.join(f'marks_{m}.csv' for m in args.markers)} in {args.out}")
    print("Do not open answer_key.csv until marking is finished: it shows the stages.")


# ---------------------------------------------------------------- rescore

def build_rescore_prompt(rubric_text, prompt_text, essay):
    lines = "\n".join(f"{label}: <one short sentence of evidence> | Score: <0-5>"
                      for _, label in CATEGORIES)
    return f"""Mark this student essay using the marking scheme below.

MARKING SCHEME
{rubric_text}

ESSAY PROMPT
{prompt_text}

STUDENT ESSAY
{essay}

For each category, first quote or describe the evidence in the essay in one
short sentence, then give a whole-number score from 0 to 5 that matches the
level descriptions. Do not add a total. Answer in exactly this format:

{lines}
"""


RESCORER_SYSTEM = """You are a careful, consistent academic writing marker.
Mark only against the marking scheme. Do not rewrite the essay or give advice."""


def parse_rescore(text):
    out = {}
    for key, label in CATEGORIES:
        pattern = re.escape(label).replace(r"\&", r"\s*&\s*").replace(r"\ ", r"\s+")
        m = re.search(pattern + r"[\s\S]{0,400}?Score:\s*\**\s*([0-5])\b", text, re.IGNORECASE)
        out[key] = int(m.group(1)) if m else None
    return out


def cmd_rescore(args):
    import requests  # only needed here
    import config

    key_path = os.path.join(args.out, "answer_key.csv")
    rows = _read_csv(key_path)
    with open(args.rubric, encoding="utf-8") as f:
        rubric_text = f.read()

    host = args.host or config.OLLAMA_HOST
    model = args.model or config.DEFAULT_MODEL
    out_rows, failures = [], 0

    for n, r in enumerate(rows, start=1):
        prompt_text = config.PROMPTS.get(r["prompt_id"], r["prompt_id"])
        user = build_rescore_prompt(rubric_text, prompt_text, r["text"])
        runs = []
        for run in range(args.runs):
            payload = {
                "model": model,
                "messages": [{"role": "system", "content": RESCORER_SYSTEM},
                             {"role": "user", "content": user}],
                "stream": False,
                "options": {"temperature": args.temperature, "seed": run,
                            "num_predict": 400},
            }
            resp = requests.post(f"{host}/api/chat", json=payload, timeout=300)
            resp.raise_for_status()
            content = (resp.json().get("message") or {}).get("content", "")
            scores = parse_rescore(content)
            if any(v is None for v in scores.values()):
                failures += 1
                continue
            runs.append(scores)

        row = {"essay_id": r["essay_id"], "runs_ok": len(runs)}
        if runs:
            for k in CAT_KEYS:
                row[k] = round(statistics.mean(s[k] for s in runs), 2)
            totals = [sum(s[k] for k in CAT_KEYS) for s in runs]
            row["total_min"], row["total_max"] = min(totals), max(totals)
        out_rows.append(row)
        print(f"  {n}/{len(rows)} {r['essay_id']}: {len(runs)}/{args.runs} runs parsed")

    fields = ["essay_id", "runs_ok"] + CAT_KEYS + ["total_min", "total_max"]
    _write_csv(os.path.join(args.out, "rescored.csv"), out_rows, fields)
    print(f"Wrote rescored.csv ({failures} runs could not be parsed and were skipped).")


# ---------------------------------------------------------------- statistics

def quadratic_weighted_kappa(a, b, min_rating=0, max_rating=5):
    """Agreement on an ordered scale: 1 is perfect, 0 is what chance would give.
    Values are rounded to whole scores first."""
    a = [int(round(x)) for x in a]
    b = [int(round(x)) for x in b]
    n_cat = max_rating - min_rating + 1
    n = len(a)
    if n == 0:
        return None
    observed = [[0] * n_cat for _ in range(n_cat)]
    for x, y in zip(a, b):
        observed[x - min_rating][y - min_rating] += 1
    hist_a = [sum(row) for row in observed]
    hist_b = [sum(observed[i][j] for i in range(n_cat)) for j in range(n_cat)]
    num = den = 0.0
    for i in range(n_cat):
        for j in range(n_cat):
            w = ((i - j) ** 2) / ((n_cat - 1) ** 2)
            expected = hist_a[i] * hist_b[j] / n
            num += w * observed[i][j]
            den += w * expected
    if den == 0:
        return 1.0 if num == 0 else None
    return 1 - num / den


def pearson(a, b):
    if len(a) < 3:
        return None
    try:
        return statistics.correlation(a, b)
    except (statistics.StatisticsError, ZeroDivisionError):
        return None


def agreement(a, b):
    """a and b are equal-length lists of scores on 0-5."""
    diffs = [y - x for x, y in zip(a, b)]
    return {
        "n": len(a),
        "exact": sum(1 for d in diffs if abs(d) < 0.5) / len(a) if a else None,
        "within1": sum(1 for d in diffs if abs(d) <= 1) / len(a) if a else None,
        "bias": statistics.mean(diffs) if diffs else None,
        "qwk": quadratic_weighted_kappa(a, b),
    }


def _fmt(x, pct=False, signed=False):
    if x is None:
        return "-"
    if pct:
        return f"{x * 100:.0f}%"
    return f"{x:+.2f}" if signed else f"{x:.2f}"


def _verdict(qwk):
    if qwk is None:
        return ""
    if qwk >= 0.8:
        return "strong"
    if qwk >= 0.6:
        return "acceptable"
    if qwk >= 0.4:
        return "moderate"
    return "weak"


# ---------------------------------------------------------------- compare

def _load_marks(path):
    marks = {}
    for r in _read_csv(path):
        scores = {k: _to_score(r.get(k)) for k in CAT_KEYS}
        if all(v is not None for v in scores.values()):
            marks[r["essay_id"]] = scores
    return marks


def _compare_table(name_a, a, name_b, b, lines):
    ids = sorted(set(a) & set(b))
    lines.append(f"\n### {name_a} vs {name_b} ({len(ids)} essays marked by both)\n")
    if len(ids) < 2:
        lines.append("Not enough essays in common to compare.\n")
        return
    lines.append(f"Bias is {name_b} minus {name_a}: positive means {name_b} marks higher.\n")
    lines.append("| Category | Exact match | Within 1 point | Bias | Weighted kappa | Reading |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for key, label in CATEGORIES:
        res = agreement([a[i][key] for i in ids], [b[i][key] for i in ids])
        lines.append(f"| {label} | {_fmt(res['exact'], pct=True)} | {_fmt(res['within1'], pct=True)} "
                     f"| {_fmt(res['bias'], signed=True)} | {_fmt(res['qwk'])} | {_verdict(res['qwk'])} |")
    ta = [sum(a[i].values()) for i in ids]
    tb = [sum(b[i].values()) for i in ids]
    r = pearson(ta, tb)
    lines.append(f"\nTotals out of 20: correlation {_fmt(r)}, average difference "
                 f"{_fmt(statistics.mean(y - x for x, y in zip(ta, tb)), signed=True)} points.\n")


def _stage_means(name, marks, stage_of, lines_row):
    means = {}
    for s in STAGES:
        totals = [sum(v.values()) for i, v in marks.items() if stage_of.get(i) == s]
        means[s] = statistics.mean(totals) if totals else None
    gain = (means["revision"] - means["baseline"]) \
        if means["revision"] is not None and means["baseline"] is not None else None
    drop = (means["session2"] - means["revision"]) \
        if means["session2"] is not None and means["revision"] is not None else None
    lines_row.append(f"| {name} | {_fmt(means['baseline'])} | {_fmt(means['revision'])} "
                     f"| {_fmt(means['session2'])} | {_fmt(gain, signed=True)} | {_fmt(drop, signed=True)} |")


def cmd_compare(args):
    key = _read_csv(os.path.join(args.out, "answer_key.csv"))
    stage_of = {r["essay_id"]: r["stage"] for r in key}

    sources = {}
    mark_files = args.marks or sorted(
        os.path.join(args.out, f) for f in os.listdir(args.out)
        if f.startswith("marks_") and f.endswith(".csv"))
    humans = []
    for path in mark_files:
        name = "Marker " + os.path.basename(path)[len("marks_"):-len(".csv")]
        m = _load_marks(path)
        if m:
            sources[name] = m
            humans.append(name)
    if not humans:
        sys.exit("No filled-in marking sheets found. Each row needs all four scores.")

    if len(humans) > 1:
        common = set.intersection(*(set(sources[h]) for h in humans))
        sources["Human average"] = {
            i: {k: statistics.mean(sources[h][i][k] for h in humans) for k in CAT_KEYS}
            for i in common}
    reference = "Human average" if len(humans) > 1 else humans[0]

    study_ai = {}
    for r in key:
        scores = {k: _to_score(r.get("ai_" + k)) for k in CAT_KEYS}
        if all(v is not None for v in scores.values()):
            study_ai[r["essay_id"]] = scores
    if study_ai:
        sources["AI (study scores)"] = study_ai

    rescored_path = os.path.join(args.out, "rescored.csv")
    if os.path.exists(rescored_path):
        rescored, spreads = {}, []
        for r in _read_csv(rescored_path):
            scores = {k: _to_score(r.get(k)) for k in CAT_KEYS}
            if all(v is not None for v in scores.values()):
                rescored[r["essay_id"]] = scores
                if r.get("total_min") not in (None, ""):
                    spreads.append(float(r["total_max"]) - float(r["total_min"]))
        if rescored:
            sources["AI (rescored)"] = rescored

    lines = ["# Marking agreement report\n",
             "Weighted kappa: 1 is perfect agreement, 0 is no better than chance. "
             "About 0.6 or higher is usually treated as acceptable for essay scoring.\n"]

    lines.append("\n## Do the human markers agree with each other?")
    if len(humans) > 1:
        for i in range(len(humans)):
            for j in range(i + 1, len(humans)):
                _compare_table(humans[i], sources[humans[i]], humans[j], sources[humans[j]], lines)
    else:
        lines.append("\nOnly one marker. Add a second marker to check the marking scheme itself.\n")

    lines.append("\n## Does the AI agree with the human marks?")
    for ai in ("AI (study scores)", "AI (rescored)"):
        if ai in sources:
            _compare_table(reference, sources[reference], ai, sources[ai], lines)

    lines.append("\n## Average total (out of 20) at each stage\n")
    lines.append("If the AI shows a bigger revision gain than the humans do, the AI was "
                 "inflating revision scores.\n")
    lines.append("| Marked by | Baseline | Revision | Session 2 | Revision gain | Session 2 change |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for name in [reference, "AI (study scores)", "AI (rescored)"]:
        if name in sources:
            _stage_means(name, sources[name], stage_of, lines)

    if "AI (rescored)" in sources and spreads:
        lines.append("\n## Does the AI give the same score twice?\n")
        lines.append(f"Across {len(spreads)} essays, the gap between an essay's highest and "
                     f"lowest total over the repeated runs averaged {statistics.mean(spreads):.2f} "
                     f"points, and was 2 or more points for "
                     f"{sum(1 for s in spreads if s >= 2)} essays.\n")

    report = "\n".join(lines)
    path = os.path.join(args.out, "agreement_report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)
    print(f"\nSaved to {path}")


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", default=DEFAULT_OUT, help="folder for all outputs (default marking_out/)")
    sub = p.add_subparsers(dest="command", required=True)

    e = sub.add_parser("export", help="make blind marking sheets from lab.db")
    e.add_argument("--db", default=os.path.join(REPO, "lab.db"))
    e.add_argument("--markers", nargs="+", default=["A", "B"], help="one sheet per marker")
    e.add_argument("--n", type=int, default=0,
                   help="roughly how many essays to include (default all); whole students are kept together")
    e.add_argument("--seed", type=int, default=42, help="shuffle seed, so the order can be recreated")
    e.set_defaults(func=cmd_export)

    r = sub.add_parser("rescore", help="score the exported essays again with the AI")
    r.add_argument("--rubric", default=os.path.join(HERE, "rubric.md"))
    r.add_argument("--runs", type=int, default=3, help="runs per essay (default 3)")
    r.add_argument("--temperature", type=float, default=0.4,
                   help="0.4 matches the study; at 0 every run gives the same answer")
    r.add_argument("--model", default=None, help="Ollama model (default from config.py)")
    r.add_argument("--host", default=None, help="Ollama address (default from config.py)")
    r.set_defaults(func=cmd_rescore)

    c = sub.add_parser("compare", help="report agreement between markers and the AI")
    c.add_argument("--marks", nargs="*", help="marking sheets (default all marks_*.csv in the output folder)")
    c.set_defaults(func=cmd_compare)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
