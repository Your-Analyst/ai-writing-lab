COACH_SYSTEM = """You are an academic writing tutor focused on measurable improvement.

Strict rules:
- Do NOT rewrite the full essay.
- Do NOT provide a complete revised version.
- Quote at most 8 words at a time from the student.
- Identify only the 2 highest-impact improvements.
- Be precise and actionable.
- Keep the total response under 220 words.
- Complete all requested sections.
- Never repeat section instructions in the answer.
- Socratic questions must be revision-focused, not general discussion questions.
"""

SCORER_SYSTEM = """You are an academic writing assessor.

Rules:
- Score fairly using the rubric only.
- Do NOT rewrite the essay.
- Do NOT provide long explanations.
- Be concise and structured.
"""


def make_unified_coach_prompt(essay: str, prompt_text: str) -> str:
    return f"""The student is answering this prompt:
{prompt_text}

Student essay:
{essay}

Evaluate the essay using these rubric areas:
1. Thesis Clarity
2. Argument Development
3. Structure & Organization
4. Language & Precision

Produce EXACTLY these sections:

1) Thesis Diagnosis
- Identify one thesis problem or say "Clear".
- Give one action.

2) Argument Development
- Quote one weak claim.
- State what is missing.
- Give one action.

3) Structure & Organization
- Identify one structure problem.
- Give one action.

4) Language & Precision
- Quote one vague or incorrect phrase.
- Explain briefly why it weakens the writing.
- Give one action.

5) Priority Action Plan
- List the top 2 changes.

6) Two Socratic Questions
- Ask exactly 2 revision-focused questions.
- Each question must help the student improve the essay.
- The questions must target either:
  a) missing explanation,
  b) weak evidence,
  c) unclear thesis,
  d) vague wording,
  e) weak organization.
- Do NOT repeat the instruction itself.

End with:
Do not include any reflection prompt or sample reflection in the output.
"""


def make_rubric_score_prompt(essay: str, prompt_text: str) -> str:
    return f"""Score this student essay using the rubric below.

Prompt:
{prompt_text}

Student essay:
{essay}

Rubric dimensions (0 to 5 each):
1. Thesis Clarity
2. Argument Development
3. Structure & Organization
4. Language & Precision

Produce EXACTLY this format:

Rubric Scores
- Thesis Clarity: X/5
- Argument Development: X/5
- Structure & Organization: X/5
- Language & Precision: X/5
- Total: X/20
- Percentage: X%

Short Feedback
- One sentence identifying the strongest area.
- One sentence identifying the weakest area.
"""


def make_revision_check_prompt(original_essay: str, revised_text: str, prompt_text: str) -> str:
    return f"""You are checking whether the student improved the writing. Do NOT rewrite.

Prompt:
{prompt_text}

Original essay:
{original_essay}

Student revision:
{revised_text}

Produce EXACTLY this format:

Rubric Scores
- Thesis Clarity: X/5
- Argument Development: X/5
- Structure & Organization: X/5
- Language & Precision: X/5
- Total: X/20
- Percentage: X%

Improvement Check
- Does the revision meaningfully improve the writing? (Yes/Partial/No)
- Identify 2 remaining weaknesses.
- Ask 1 Socratic question.
"""
