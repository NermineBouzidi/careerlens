import html
import re
from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


@lru_cache
def _read(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


def load_system_prompt() -> str:
    return _read("system").strip()


def render_prompt(name: str, **values: str) -> str:
    # Single pass: text that is inserted is never scanned again for placeholders.
    return _PLACEHOLDER.sub(lambda match: values[match.group(1)], _read(name)).strip()


def escape_untrusted(text: str) -> str:
    """Stop CV or job text from closing our <tags> and escaping its data block."""
    return html.escape(text, quote=False)
