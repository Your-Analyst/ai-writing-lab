import re


def parse_rubric_scores(text: str):
    patterns = {
        "thesis_clarity": r"Thesis Clarity:\s*(\d)/5",
        "argument_development": r"Argument Development:\s*(\d)/5",
        "structure_organization": r"Structure\s*&\s*Organization:\s*(\d)/5",
        "language_precision": r"Language\s*&\s*Precision:\s*(\d)/5",
        "total_score": r"Total:\s*(\d+)/20",
        "percentage": r"Percentage:\s*([\d.]+)%",
    }

    results = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        results[key] = match.group(1) if match else None

    return results