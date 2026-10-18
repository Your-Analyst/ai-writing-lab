# AI Writing Lab

**A research platform that tests whether a tightly constrained AI writing coach can produce measurable, lasting improvement in students' academic writing, without writing for them.**

Built as the software for my Master's final project, *Designing a Structured AI-Assisted Writing Intervention for Measurable Writing Improvement in Higher Education* (Master's in Artificial Intelligence: Model Management and Implementation, Structuralia, 2026).

---

## The problem

Generative AI makes it easy for students to hand over their thinking. Most AI writing tools rewrite work for students, which raises integrity concerns and gives no evidence that anyone actually learned anything. This project asks a narrower question: **if the AI may only diagnose and question, never rewrite, do students' scores improve, and does the improvement carry over to new writing?**

## Study design built into the app

| Stage | What happens | What is measured |
|---|---|---|
| Consent and privacy | Participant consent and data-protection agreement (student or teacher track) | Recorded before any data is collected |
| **Session 1: Baseline** | Student writes an essay on a set prompt and submits a final version | AI rubric score (baseline) |
| Coaching | The AI coach gives structured feedback (see below) | Response and latency logged |
| Reflection | Student must reflect on the feedback before continuing | Reflection text |
| Revision | Student revises; the AI checks whether the revision improved the essay | Rubric score (revision) and improvement judgement |
| **Session 2: Transfer** | Student writes a **new** essay with no coaching | Rubric score (Session 2) |
| Post-study survey | Clarity, helpfulness of feedback, rubric and reflection, ease of use, perceived improvement, responsible AI use (plus teaching value for teachers) | Survey responses |

This produces three research measures: **immediate improvement** (revision minus baseline), **retained improvement** (Session 2 minus baseline) and the **transfer gap**.

## The AI coach (local LLM)

- Runs **Mistral 7B locally through [Ollama](https://ollama.com)**, so essays never leave the machine.
- Strict system rules: no rewriting, no full revised version, quote at most 8 words, only the 2 highest-impact improvements, under 220 words.
- Fixed output structure: **Thesis Diagnosis, Argument Development, Structure and Organization, Language and Precision, a Priority Action Plan, and two revision-focused Socratic questions.**
- A separate **scorer** prompt rates essays on four rubric dimensions (Thesis Clarity, Argument Development, Structure and Organization, Language and Precision; 0–5 each, out of 20). Regex parsing turns the model's output into structured scores.

## Researcher dashboard (password-protected)

- Live counts of consents, submissions, coach interactions, reflections, revision checks and rubric scores
- Summary metrics: mean baseline, revision and Session 2 scores; immediate and retained improvement; transfer gap
- Exports: JSON, per-table CSV, improvement datasets (overall and per rubric category), and a **Word report for each participant**
- Database backup and reset tools

## Architecture

```
app.py ──► ui.py (stage router)
              ├── ui_sidebar.py       participant setup, researcher login
              ├── ui_consent.py       consent and data-protection forms
              ├── ui_session.py       writing, coaching, reflection, revision
              ├── ui_survey.py        post-study survey
              └── ui_dashboard.py     researcher dashboard and exports
service_progress.py   works out each participant's next stage
service_scoring.py    rubric scoring through the LLM
llm.py                Ollama REST client (/api/chat, /api/tags)
prompts.py            coach, scorer and revision-check prompts
db.py                 SQLite schema (8 tables) and data access
export_utils.py       JSON/CSV exports and improvement metrics
export_report.py      Word participant reports (python-docx)
utils_parsing.py      rubric score parsing
utils_state.py        Streamlit session state
config.py             settings, prompts and thresholds
```

**Stack:** Python · Streamlit · SQLite · Ollama (Mistral 7B) · python-docx

## Run it

1. Install [Python 3.10+](https://www.python.org/) and [Ollama](https://ollama.com/download), then:
   ```bash
   ollama pull mistral:7b
   pip install -r requirements.txt
   ```
2. *(Optional)* To enable the researcher dashboard, set a password before starting:
   ```bash
   # Windows (PowerShell)
   $env:RESEARCHER_PASSWORD = "choose-a-password"
   # macOS / Linux
   export RESEARCHER_PASSWORD="choose-a-password"
   ```
   If no password is set, researcher mode stays disabled.
3. Start the app:
   ```bash
   streamlit run app.py
   ```

The database (`lab.db`) and `exports/` folder are created automatically and are excluded from this repository.

## Ethics and data protection

- Anonymous participant codes; a name is optional
- Explicit consent and a data-protection agreement before any data is collected
- All processing is local: no essays are sent to third-party AI services
- **No participant data is included in this repository**

## Limitations

- Rubric scores come from the same local model that coaches, so they are AI estimates, not human grades.
- A 7B model can occasionally break the required output format; such responses are not saved as scores.
- Built for a small study on one machine (SQLite, single local Ollama instance).

## Screenshots

_Add screenshots of the coaching view, the revision check and the researcher dashboard here._

## Author

**Brittany Jackson**, BSc Computer Information Systems (UTech, Jamaica)
