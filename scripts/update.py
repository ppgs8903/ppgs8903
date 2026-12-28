#!/usr/bin/env python3
"""Auto-update GitHub profile README: latest YouTube videos + recent GitHub activity.
Standard library only. Run from repo root: python3 scripts/update.py
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UC63RGO88HCi10LZ5FZZJHmw"
GITHUB_USER = "ppgs8903"
README = Path(__file__).resolve().parent.parent / "README.md"
UA = {"User-Agent": "github-profile-auto/1.0"}


def fetch(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def latest_videos(limit=5):
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
    root = ET.fromstring(fetch(url))
    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    videos = []
    for entry in root.findall("atom:entry", ns)[:limit]:
        title = entry.findtext("atom:title", default="", namespaces=ns).strip()
        link_el = entry.find("atom:link[@rel='alternate']", ns)
        link = link_el.get("href") if link_el is not None else ""
        if title and link:
            videos.append(f"- [{title}]({link})")
    return videos


def recent_activity(limit=5):
    url = f"https://api.github.com/users/{GITHUB_USER}/events/public?per_page=30"
    events = json.loads(fetch(url, {"Accept": "application/vnd.github+json"}))
    lines, seen = [], set()
    for e in events:
        repo = e.get("repo", {}).get("name", "")
        typ = e.get("type", "")
        if not repo:
            continue
        if typ == "PushEvent":
            text = f"⬆️ Pushed to [{repo}](https://github.com/{repo})"
        elif typ == "CreateEvent":
            text = f"🌱 Created [{repo}](https://github.com/{repo})"
        elif typ == "PullRequestEvent":
            pr = e.get("payload", {}).get("pull_request", {})
            text = f"🔀 Pull request in [{repo}](https://github.com/{repo}): {pr.get('title', '')}"
        elif typ == "IssuesEvent":
            issue = e.get("payload", {}).get("issue", {})
            text = f"🐛 Issue in [{repo}](https://github.com/{repo}): {issue.get('title', '')}"
        elif typ == "WatchEvent":
            text = f"⭐ Starred [{repo}](https://github.com/{repo})"
        elif typ == "ForkEvent":
            text = f"🍴 Forked [{repo}](https://github.com/{repo})"
        else:
            continue
        if text in seen:
            continue
        seen.add(text)
        lines.append(f"- {text}")
        if len(lines) >= limit:
            break
    return lines


def replace_section(text, marker, lines):
    pattern = re.compile(
        rf"(<!-- {marker}:START -->).*?(<!-- {marker}:END -->)", re.DOTALL
    )
    if not pattern.search(text):
        raise SystemExit(f"marker {marker} not found in README.md")
    body = "\n" + "\n".join(lines) + "\n"
    return pattern.sub(lambda m: m.group(1) + body + m.group(2), text)


def main():
    text = README.read_text(encoding="utf-8")
    try:
        videos = latest_videos()
    except Exception as e:  # keep existing list if feed is unreachable
        print(f"YouTube feed failed ({e}); leaving YOUTUBE section unchanged", file=sys.stderr)
        videos = []
    if not videos:
        print("No videos fetched; leaving YOUTUBE section unchanged", file=sys.stderr)
    else:
        text = replace_section(text, "YOUTUBE", videos)
        print(f"Updated {len(videos)} videos:")
        print("\n".join(videos))
    try:
        activity = recent_activity()
    except Exception as e:
        print(f"GitHub API failed ({e}); leaving ACTIVITY section unchanged", file=sys.stderr)
        activity = []
    if not activity:
        print("No public activity fetched; leaving ACTIVITY section unchanged", file=sys.stderr)
    else:
        text = replace_section(text, "ACTIVITY", activity)
        print(f"Updated {len(activity)} activity lines:")
        print("\n".join(activity))
    README.write_text(text, encoding="utf-8")
    print("README.md updated")


if __name__ == "__main__":
    main()
