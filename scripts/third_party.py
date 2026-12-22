"""Writes THIRD_PARTY_NOTICES.md: the packages the website and the API ship with, and their licences.

    apps/api/.venv/bin/python scripts/third_party.py          write the file
    apps/api/.venv/bin/python scripts/third_party.py --check  fail if it is out of date

It reads the installed packages, so run `pnpm install` and, in apps/api, `uv sync` first.
Development tools are left out: they are not given to anyone.
"""

# ruff: noqa: E501 (the text is one line a paragraph)

import importlib.metadata
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "THIRD_PARTY_NOTICES.md"

HEAD = """# Third-party notices

ThinkTrace is built with the packages below. Each keeps its own licence; the full texts come with the packages. ThinkTrace's own code and content are covered by [LICENSE](LICENSE), not by these.

Written by `scripts/third_party.py`. Do not edit by hand.

## Worth knowing

- **Pyodide** (MPL-2.0) runs learners' Python and is served with the website, unchanged. It contains the Python interpreter and standard library (PSF-2.0). Its source: https://github.com/pyodide/pyodide.
- **psycopg** (LGPL-3.0) is used by the API as an ordinary, replaceable package, unchanged.
- **Schibsted Grotesk** and **Recursive** are fonts under the SIL Open Font License 1.1, which does not allow selling them on their own.
- **Speech to text** is optional and not in this list: faster-whisper (MIT) and the packages it needs, and a speech model that whoever runs the site downloads.
- The base images, ffmpeg and PostgreSQL are used in a deployment but are not part of this repository.
"""


def python_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def licence(package: importlib.metadata.Distribution) -> str:
    facts = package.metadata
    if expression := facts.get("License-Expression"):
        return expression
    classes = [c.split(" :: ")[-1] for c in facts.get_all("Classifier") or [] if "License ::" in c]
    return "; ".join(classes) or (facts.get("License") or "not stated").splitlines()[0]


def website() -> list[tuple[str, str, str]]:
    command = ["pnpm", "licenses", "list", "--prod", "--json"]
    found = subprocess.run(command, cwd=ROOT / "apps" / "web", capture_output=True, text=True, check=True)
    return sorted(
        (package["name"], ", ".join(package["versions"]), name)
        for name, packages in json.loads(found.stdout).items()
        for package in packages
        # Types are for the compiler and do not reach the site.
        if not package["name"].startswith("@types/")
    )


def api() -> list[tuple[str, str, str]]:
    command = ["uv", "export", "--locked", "--no-default-groups", "--no-emit-project", "--no-hashes"]
    found = subprocess.run(command, cwd=ROOT / "apps" / "api", capture_output=True, text=True, check=True)
    shipped = {python_name(name) for name in re.findall(r"^([\w.-]+)==", found.stdout, re.M)}
    return sorted(
        (python_name(package.metadata["Name"]), package.version, licence(package))
        for package in importlib.metadata.distributions()
        if python_name(package.metadata["Name"]) in shipped
    )


def table(rows: list[tuple[str, str, str]]) -> str:
    lines = [f"| {name} | {version} | {terms} |" for name, version, terms in rows]
    return "\n".join(["| Package | Version | Licence |", "|---|---|---|", *lines])


def main() -> int:
    text = f"{HEAD}\n## Website\n\n{table(website())}\n\n## API\n\n{table(api())}\n"
    if "--check" in sys.argv:
        if OUT.read_text(encoding="utf-8") == text:
            return 0
        print("THIRD_PARTY_NOTICES.md is out of date: run scripts/third_party.py")
        return 1
    OUT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
