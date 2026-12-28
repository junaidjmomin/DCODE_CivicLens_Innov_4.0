"""Standard-library-only portfolio checks. Does not import or run the app."""

import ast
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    failures = []
    python_files = list((ROOT / "backend").glob("*.py"))
    for folder in ("backend/app", "backend/migrations", "backend/tests", "tools"):
        python_files.extend((ROOT / folder).rglob("*.py"))
    for path in python_files:
        try:
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path.relative_to(ROOT)))
        except SyntaxError as error:
            # Never include source lines, which could contain private data.
            failures.append(f"Syntax error: {path.relative_to(ROOT)}:{error.lineno}")

    manifests = [ROOT / "package.json"] + list(ROOT.glob("*/package.json"))
    for path in manifests:
        json.loads(path.read_text(encoding="utf-8"))

    documents = [ROOT / "README.md"] + list((ROOT / "docs").rglob("*.md"))
    for path in documents:
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if "://" in target or target.startswith("#"):
                continue
            local = target.split("#", 1)[0]
            if local and not (path.parent / local).exists():
                failures.append(f"Missing local link: {path.relative_to(ROOT)} -> {local}")

    settings_tree = ast.parse((ROOT / "backend/app/core/config.py").read_text(encoding="utf-8"))
    for node in ast.walk(settings_tree):
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if any(word in node.target.id for word in ("secret", "api_key", "private_key")):
                if not isinstance(node.value, ast.Constant) or node.value.value != "":
                    failures.append(f"Nonempty sensitive default: {node.target.id}")

    for path in (ROOT / ".env.example", ROOT / "dashboard/.env.example"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if any(word in name for word in ("SECRET", "KEY", "TOKEN")) and value.strip():
                failures.append(f"Nonempty sensitive example variable: {path.name}: {name}")

    for failure in failures:
        print(failure)
    print(f"Parsed {len(python_files)} Python sources, {len(manifests)} package manifests, "
          f"checked {len(documents)} documentation files and local configuration defaults.")
    print(f"Failures: {len(failures)}")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
