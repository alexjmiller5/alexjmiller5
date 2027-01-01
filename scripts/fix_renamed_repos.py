#!/usr/bin/env python3
"""Rewrite README links to renamed repos. Exit 1 if a linked repo is gone or private."""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

OWNER = "alexjmiller5"
LINK = re.compile(rf"(github(?:usercontent)?\.com/{OWNER}/)([\w.-]+)")


def current_name(name):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{OWNER}/{name}",
        headers={"User-Agent": "profile-readme", "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:  # follows the rename redirect
            return json.load(response)["name"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def fix(text, lookup):
    names = {name: lookup(name) for name in sorted({m[2] for m in LINK.finditer(text)})}
    text = LINK.sub(lambda m: m[1] + (names[m[2]] or m[2]), text)
    text = re.sub(r"\*\*\[([\w.-]+)\]", lambda m: f"**[{names.get(m[1]) or m[1]}]", text)
    return text, [name for name, now in names.items() if now is None]


def self_check():
    text = (
        "- **[old](https://github.com/alexjmiller5/old)** - old tool\n"
        "- **[old-two](https://github.com/alexjmiller5/old-two)** <img src='https://raw.githubusercontent.com/alexjmiller5/old/main/a.svg'>\n"
        "- **[gone](https://github.com/alexjmiller5/gone)**\n"
    )
    fixed, missing = fix(text, {"old": "new", "old-two": "old-two", "gone": None}.get)
    assert fixed == text.replace("[old]", "[new]").replace("alexjmiller5/old)", "alexjmiller5/new)").replace("alexjmiller5/old/", "alexjmiller5/new/")
    assert missing == ["gone"]


if __name__ == "__main__":
    self_check()
    readme = Path(__file__).resolve().parents[1] / "README.md"
    fixed, missing = fix(readme.read_text(), current_name)
    readme.write_text(fixed)
    if missing:
        sys.exit(f"Linked repos that no longer exist or are private: {', '.join(missing)}")
