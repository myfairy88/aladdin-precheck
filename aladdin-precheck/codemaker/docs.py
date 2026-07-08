from pathlib import Path

DOCS_DIR = Path("docs")


def load_base_docs() -> str:
    modules_file = DOCS_DIR / "modules.md"
    if not modules_file.exists():
        return ""
    return modules_file.read_text(encoding="utf-8")
