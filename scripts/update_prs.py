#!/usr/bin/env python3
"""Update the recent merged PRs section in README.md."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

USERNAME = "Andrushika"
LIMIT = 5
START_MARKER = "<!-- RECENT_PRS:START -->"
END_MARKER = "<!-- RECENT_PRS:END -->"
BACKPORT_RE = re.compile(r"^\[v\d+-\d+-test\]", re.IGNORECASE)


def fetch_recent_merged_prs() -> list[dict]:
    query = f"author:{USERNAME} is:pr is:merged is:public -repo:{USERNAME}/{USERNAME}"
    url = (
        "https://api.github.com/search/issues?"
        + urllib.parse.urlencode(
            {"q": query, "sort": "updated", "order": "desc", "per_page": 30}
        )
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-readme",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    items = [
        item
        for item in data.get("items", [])
        if item.get("closed_at") and not BACKPORT_RE.match(item.get("title", "").strip())
    ]
    items.sort(key=lambda item: item["closed_at"], reverse=True)
    return items[:LIMIT]


def format_date(iso_ts: str) -> str:
    parsed = dt.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    return f"{parsed.strftime('%b')} {parsed.day}"


def render_pr_list(items: list[dict]) -> str:
    blocks = []
    for item in items:
        repo = "/".join(item["repository_url"].rstrip("/").split("/")[-2:])
        number = item["number"]
        title = html.escape(item["title"].strip())
        url = html.escape(item["html_url"], quote=True)
        date_str = format_date(item["closed_at"])
        blocks.append(
            "<p>\n"
            f'<a href="{url}"><img src="./merged.svg" width="14" height="14" alt="merged" /></a>'
            f'&nbsp; <a href="{url}"><strong>{title}</strong></a><br/>\n'
            f"<sub>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<code>{html.escape(repo)}#{number}</code> · {date_str}</sub>\n"
            "</p>"
        )
    return "\n\n".join(blocks)


def main() -> None:
    readme_path = Path(__file__).resolve().parent.parent / "README.md"
    content = readme_path.read_text(encoding="utf-8")

    items = fetch_recent_merged_prs()
    rendered = render_pr_list(items)
    replacement = f"{START_MARKER}\n{rendered}\n{END_MARKER}"

    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError("Could not find RECENT_PRS markers in README.md")

    updated = pattern.sub(lambda _: replacement, content, count=1)
    if updated != content:
        readme_path.write_text(updated, encoding="utf-8")
        print("Updated README.md")
    else:
        print("No changes needed")


if __name__ == "__main__":
    main()
