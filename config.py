import os

APP_TITLE = "AI Writing Lab (Unified Coach)"
DB_PATH = "lab.db"
EXPORT_DIR = "exports"

# Researcher-only access.
# Set the RESEARCHER_PASSWORD environment variable before starting the app.
# If it is not set, researcher mode stays disabled.
RESEARCHER_PASSWORD = os.environ.get("RESEARCHER_PASSWORD", "")

# Ollama runs locally on your laptop
OLLAMA_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "mistral:7b"  # must match `ollama list`

# Intervention settings
MIN_SAVE_WORDS = 50
MIN_COACH_WORDS = 20
REFLECTION_MIN_WORDS = 5

PROMPTS = {
    "P1": "Should universities allow AI writing tools for assignments? Argue your position.",
    "P2": "Discuss one benefit and one risk of AI-assisted writing for student learning.",
    "P3": "Explain how AI tools could be used ethically in academic writing and why guidelines matter.",
}