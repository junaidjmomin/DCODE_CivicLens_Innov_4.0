"""Check working-tree hygiene without dependencies or credential-value output.

Adapted from AgentSetu-ready's repository guard. This is a signature check of
tracked and non-ignored new files, not a history scan or a security audit.
"""

from pathlib import Path, PurePosixPath
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(
    rb"(?:app-sk-[A-Za-z0-9_.-]{15,}|gsk_[A-Za-z0-9_]{20,}|"
    rb"sk-proj-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|"
    rb"pcsk_[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35})"
)
PRIVATE_KEY = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")
GENERATED_PARTS = {
    ".data", ".claude", ".next", ".venv", "venv", "node_modules",
    "__pycache__", ".pytest_cache", ".expo", "dist", "build",
    ".browser-profile", ".chrome-profile",
}
LOCAL_PATHS = {
    "backend/uploads", "backend/logs", "backend/cache", "backend/reports",
    "backend/ward_issues.json", "backend/error_err.txt",
    "blockchain/artifacts", "blockchain/cache", "blockchain/typechain-types",
}


def forbidden_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    filename = parts[-1].lower()
    environment = filename == ".env" or filename.startswith(".env.")
    example = filename.startswith(".env.") and filename.endswith(".example")
    generated = any(
        part.lower() in GENERATED_PARTS
        or part.lower().startswith(("chrome-profile", "browser-profile"))
        for part in parts
    )
    local = any(path == prefix or path.startswith(prefix + "/") for prefix in LOCAL_PATHS)
    artifact = bool(re.search(r"\.(?:db|sqlite|sqlite3)(?:-.*)?$", filename))
    artifact = artifact or filename.endswith((".pyc", ".log", ".pem", ".key", ".p12", ".pfx"))
    return (environment and not example) or generated or local or artifact


def credential_signature(content: bytes) -> bool:
    return bool(TOKEN.search(content) or PRIVATE_KEY.search(content))


def main() -> int:
    try:
        output = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        print("FAIL: Cannot enumerate repository files with git.")
        return 1

    failures = []
    checked = 0
    for relative in sorted(set(filter(None, output.decode("utf-8").split("\0")))):
        file = ROOT / relative
        # Check existing working-tree files; CI checks the committed checkout.
        if not file.exists() and not file.is_symlink():
            continue
        if file.is_symlink():
            failures.append((relative, "symlink requires manual review"))
            continue
        if forbidden_path(relative):
            failures.append((relative, "local configuration or generated artifact must not be tracked"))
            continue
        if not file.is_file():
            continue
        checked += 1
        try:
            content = file.read_bytes()
        except OSError:
            failures.append((relative, "cannot read file"))
            continue
        if credential_signature(content):
            failures.append((relative, "credential signature detected; values withheld"))

    for path, reason in failures:
        print(f"FAIL: {path}: {reason}")
    print(f"Repository hygiene: {checked} files checked; {len(failures)} findings.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
