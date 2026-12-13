from pathlib import Path
from app.core.config import get_settings


def load_prompt(name: str, **variables: object) -> str:
    """Load a versioned prompt template from /prompts and render variables."""
    prompts_dir = Path(get_settings().PROMPTS_DIR)
    prompt_path = prompts_dir / name
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt template not found: {prompt_path}")
    text = prompt_path.read_text(encoding="utf-8")
    for key, val in variables.items():
        text = text.replace(f"{{{{{key}}}}}", str(val))
    return text
