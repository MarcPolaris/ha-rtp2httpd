"""Build a draft release body for rtp2httpd.

Chinese notes come from CHANGELOG.md (source of truth). English headings are
generated from conventional commits for the human reviewer to finish before
publishing. No install instructions or disclaimers are emitted.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

VERSION = os.environ["VERSION"]
BASE_TAG = os.environ["BASE_TAG"] or "v0.0.0"
CHANGELOG = Path("CHANGELOG.md")


def changelog_section() -> str:
    if not CHANGELOG.exists():
        return ""
    text = CHANGELOG.read_text(encoding="utf-8")
    match = re.search(
        rf"^##\s+{re.escape(VERSION)}\b[^\n]*\n(.*?)(?=^##\s|\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""


def commits() -> list[str]:
    result = subprocess.run(
        ["git", "log", "--no-merges", "--pretty=format:%s", f"{BASE_TAG}..HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def english_group(subjects: list[str], prefix: str) -> list[str]:
    return [
        subject.split(":", 1)[1].strip()
        for subject in subjects
        if subject.lower().startswith(f"{prefix}:")
    ]


subjects = commits()
zh = changelog_section()
features = english_group(subjects, "feat")
fixes = english_group(subjects, "fix")
chores = english_group(subjects, "chore")
others = [s for s in subjects if not re.match(r"^(feat|fix|chore):", s, re.IGNORECASE)]

lines = [
    "<!-- 发布前请整理：中文段在前、English 段在后，按 Features / Bug Fixes / Chores / Improvements 分组。",
    "     正文只写本版实际改动，不要写安装步骤与免责声明。 -->",
    "",
    "## 中文",
    "",
]
lines.extend(zh.splitlines() if zh else ["- 见下方提交记录。"])
lines.extend([
    "",
    "## English",
    "",
    "<!-- Reviewer: write the English summary before publishing; source commits are grouped below. -->",
    "",
])

for heading, items in (
    ("Features", features),
    ("Bug Fixes", fixes),
    ("Chores", chores),
    ("Improvements", others),
):
    if items:
        lines.append(f"### {heading}")
        lines.append("")
        lines.extend(f"- {item}" for item in items)
        lines.append("")

if not any((features, fixes, chores, others)):
    lines.append("- See the Chinese notes above.")

Path("release_notes.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
