import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SECRET_ASSIGNMENT = re.compile(
    r"(?im)^\s*(?:export\s+)?"
    r"(SECRET_KEY|CSRF_SECRET|TELEGRAM_BOT_TOKEN|TELEGRAM_WEBHOOK_SECRET|SEED_PLATFORM_PASSWORD|SEED_TENANT_PASSWORD)"
    r"\s*=\s*(?!\$|\{\{|<)([^\s#]+)"
)
SECRET_LITERAL = re.compile(
    r"(?i)\b(secret_key|csrf_secret|telegram_bot_token|telegram_webhook_secret|password)\b"
    r"\s*[:=]\s*[\"']([^\"']{8,})[\"']"
)
P2 = re.compile(r"\bP2\b")
PLACEHOLDERS = ("test-", "ci-", "placeholder", "change-me", "xxxxx")
EXCLUDED_PREFIXES = (".venv/", "node_modules/", "web/dist/", "var/")
P2_ALLOWED = {"scripts/ci_checks.py", "tools/check_plan.py"}
CODE_SUFFIXES = {".py", ".js", ".mjs", ".ts", ".tsx", ".json", ".yml", ".yaml"}


def git_files(*args: str) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def changed_files() -> list[str]:
    files = set(git_files("diff", "--name-only", "HEAD"))
    files.update(git_files("diff", "--cached", "--name-only"))
    files.update(git_files("ls-files", "--others", "--exclude-standard"))
    return sorted(files)


def main() -> int:
    findings: list[str] = []
    checked = 0
    for relative in changed_files():
        path = ROOT / relative
        if relative.startswith(EXCLUDED_PREFIXES) or not path.is_file() or path.suffix not in CODE_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        checked += 1
        for line_number, line in enumerate(text.splitlines(), 1):
            for pattern in (SECRET_ASSIGNMENT, SECRET_LITERAL):
                for match in pattern.finditer(line):
                    key = match.group(1).lower()
                    value = match.group(2).strip("\"',`")
                    if value.lower().startswith(PLACEHOLDERS):
                        continue
                    if key == "password" and (
                        not any(character.isdigit() for character in value)
                        or any(character.isspace() for character in value)
                    ):
                        continue
                    findings.append(f"{relative}:{line_number}: posible secreto en el diff")
            if relative not in P2_ALLOWED and not relative.startswith("docs/") and P2.search(line):
                findings.append(f"{relative}:{line_number}: etiqueta P2 en el diff")

    unique = sorted(set(findings))
    for finding in unique:
        print(f"  x {finding}")
    print(f"  Archivos revisados: {checked}; hallazgos: {len(unique)}")
    return 1 if unique else 0


if __name__ == "__main__":
    sys.exit(main())
