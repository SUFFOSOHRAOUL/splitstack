#!/usr/bin/env python3
"""
Turn SplitStack's user-stories.md into a GitHub backlog.

What it creates in your repo:
  * one issue per user story, with the acceptance criteria as a checklist
  * labels: "user story", "MVP", "V2", and one label per epic
  * milestones: "MVP" and "V2"
  * (optional, --project) a GitHub Project board with every issue on it

It is safe to run more than once: labels are updated, and stories that
already have an issue (matched by the "US-x.y" id in the title) are skipped.

Requirements: Python 3.8+ and the GitHub CLI (https://cli.github.com),
logged in with `gh auth login`.

Usage:
  python create_backlog.py --repo SUFFOSOHRAOUL/splitstack --dry-run
  python create_backlog.py --repo SUFFOSOHRAOUL/splitstack
  python create_backlog.py --repo SUFFOSOHRAOUL/splitstack --project
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

EPIC_COLORS = ["1f6feb", "8250df", "bf3989", "d1242f", "bc4c00", "4d2d00", "0e8a16"]
PROJECT_TITLE = "SplitStack backlog"
DOC_PATH_IN_REPO = "docs/user-stories.md"


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

@dataclass
class Story:
    id: str                 # "US-3.1"
    title: str              # "Add an expense split equally"
    priority: str           # "MVP" or "V2"
    epic_number: int
    epic_title: str
    narrative: list = field(default_factory=list)
    criteria: list = field(default_factory=list)
    notes: list = field(default_factory=list)


@dataclass
class Epic:
    number: int
    title: str
    intro: list = field(default_factory=list)
    trailer: list = field(default_factory=list)
    stories: list = field(default_factory=list)

    @property
    def label(self) -> str:
        short = re.sub(r"\s*\(.*?\)\s*", " ", self.title).strip()
        if len(short) > 30 and " and " in short:
            short = short.split(" and ")[0]
        return f"epic {self.number}: {short}"[:50].lower()


EPIC_RE = re.compile(r"^## Epic (\d+): (.+)$")
STORY_RE = re.compile(r"^### (US-[\w.]+) (.+) \((MVP|V2)\)\s*$")


def parse(md_text: str) -> list:
    epics = []
    epic = None
    story = None
    section = None  # intro | narrative | criteria | notes | trailer

    for raw in md_text.splitlines():
        line = raw.rstrip()

        m = EPIC_RE.match(line)
        if m:
            epic = Epic(int(m.group(1)), m.group(2).strip())
            epics.append(epic)
            story, section = None, "intro"
            continue

        if line.startswith("## ") or line.strip() == "---":
            epic, story, section = None, None, None
            continue

        if epic is None:
            continue

        m = STORY_RE.match(line)
        if m:
            story = Story(m.group(1), m.group(2).strip(), m.group(3), epic.number, epic.title)
            epic.stories.append(story)
            section = "narrative"
            continue

        if line.startswith("**Technical notes"):
            story, section = None, "trailer"
            epic.trailer.append(line)
            continue

        if section == "intro":
            epic.intro.append(line)
        elif section == "trailer":
            epic.trailer.append(line)
        elif story is not None:
            if line.strip() == "**Acceptance criteria**":
                section = "criteria"
            elif line.startswith("**Notes:**"):
                section = "notes"
                story.notes.append(line[len("**Notes:**"):].strip())
            elif section == "criteria" and line.startswith("- "):
                story.criteria.append(line[2:].strip())
            elif section == "notes" and line.strip():
                story.notes.append(line.strip())
            elif section == "narrative" and line.strip():
                story.narrative.append(line.strip())

    return epics


def issue_title(s: Story) -> str:
    return f"{s.id} {s.title}"


def issue_body(s: Story, epic: Epic, repo: str) -> str:
    parts = ["## User story", "\n".join(s.narrative), "", "## Acceptance criteria"]
    parts += [f"- [ ] {ac}" for ac in s.criteria]

    if s.notes:
        parts += ["", "## Notes", "\n".join(s.notes)]

    context_text = "\n".join(epic.intro).strip()
    if epic.trailer:
        context_text += "\n\n" + "\n".join(epic.trailer).strip()
    context_text = context_text.strip()
    if context_text:
        parts += ["", f"<details><summary>Epic {epic.number} context</summary>", "", context_text, "", "</details>"]

    parts += [
        "",
        "## Definition of done",
        "- [ ] Every acceptance criterion has a passing automated test named after its AC id",
        "- [ ] Endpoint(s) documented in Swagger",
        "- [ ] React screen works against the real API",
        "",
        "---",
        f"**Epic {epic.number}:** {epic.title}  ·  **Priority:** {s.priority}  ·  "
        f"**Source:** [`{DOC_PATH_IN_REPO}`](https://github.com/{repo}/blob/main/{DOC_PATH_IN_REPO})",
    ]
    return "\n".join(parts).strip() + "\n"


# --------------------------------------------------------------------------
# GitHub CLI helpers
# --------------------------------------------------------------------------

def gh(*args, check=True) -> str:
    result = subprocess.run(
        ["gh", *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} ... failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def ensure_gh_ready(repo: str):
    if shutil.which("gh") is None:
        sys.exit("The GitHub CLI (gh) isn't installed. Get it from https://cli.github.com, then run `gh auth login`.")
    status = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
    if status.returncode != 0:
        sys.exit("You're not logged in to the GitHub CLI. Run `gh auth login` first.")
    try:
        gh("repo", "view", repo, "--json", "name")
    except RuntimeError:
        sys.exit(f"Can't open the repo {repo}. Check the name and that your account can push to it.")


def ensure_labels(repo: str, epics: list):
    labels = [
        ("user story", "c5def5", "A user story from docs/user-stories.md"),
        ("MVP", "0e8a16", "Needed for the first deployable version"),
        ("V2", "bfbfbf", "Added after the MVP works end to end"),
    ]
    for i, e in enumerate(epics):
        labels.append((e.label, EPIC_COLORS[i % len(EPIC_COLORS)], e.title[:100]))
    for name, color, desc in labels:
        gh("label", "create", name, "--color", color, "--description", desc, "--force", "-R", repo)
        print(f"  label     {name}")


def ensure_milestones(repo: str):
    existing = json.loads(gh("api", f"repos/{repo}/milestones?state=all&per_page=100") or "[]")
    titles = {m["title"] for m in existing}
    wanted = {
        "MVP": "First deployable version: every MVP story done and deployed.",
        "V2": "Improvements after the MVP works end to end.",
    }
    for title, desc in wanted.items():
        if title in titles:
            print(f"  milestone {title} (already exists)")
        else:
            gh("api", f"repos/{repo}/milestones", "-f", f"title={title}", "-f", f"description={desc}")
            print(f"  milestone {title}")


def existing_issues(repo: str) -> dict:
    data = json.loads(gh("issue", "list", "-R", repo, "--state", "all", "--limit", "1000", "--json", "title,url") or "[]")
    found = {}
    for item in data:
        m = re.match(r"^(US-[\w.]+)\b", item["title"])
        if m:
            found[m.group(1)] = item["url"]
    return found


def create_issue(repo: str, story: Story, epic: Epic) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(issue_body(story, epic, repo))
        body_path = f.name
    try:
        return gh(
            "issue", "create", "-R", repo,
            "--title", issue_title(story),
            "--body-file", body_path,
            "--label", "user story",
            "--label", story.priority,
            "--label", epic.label,
            "--milestone", story.priority,
        ).splitlines()[-1]
    finally:
        Path(body_path).unlink(missing_ok=True)


def ensure_project(owner: str) -> str:
    try:
        projects = json.loads(gh("project", "list", "--owner", owner, "--format", "json", "--limit", "100"))
    except RuntimeError as err:
        if "scope" in str(err).lower():
            sys.exit("Your gh login can't manage Projects yet. Run `gh auth refresh -s project`, then run this again with --project.")
        raise
    for p in projects.get("projects", []):
        if p.get("title") == PROJECT_TITLE:
            print(f"  project   {PROJECT_TITLE} (already exists, #{p['number']})")
            return str(p["number"])
    created = json.loads(gh("project", "create", "--owner", owner, "--title", PROJECT_TITLE, "--format", "json"))
    print(f"  project   {PROJECT_TITLE} (#{created['number']})")
    return str(created["number"])


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Create the SplitStack backlog on GitHub from user-stories.md.")
    ap.add_argument("--repo", required=True, help="owner/name, for example SUFFOSOHRAOUL/splitstack")
    ap.add_argument("--stories", default=None, help="path to user-stories.md (default: next to this script)")
    ap.add_argument("--project", action="store_true", help="also create a GitHub Project board and add every issue")
    ap.add_argument("--dry-run", action="store_true", help="parse and preview only, change nothing on GitHub")
    args = ap.parse_args()

    stories_path = Path(args.stories) if args.stories else Path(__file__).with_name("user-stories.md")
    if not stories_path.exists():
        sys.exit(f"Can't find {stories_path}. Put user-stories.md next to this script or pass --stories.")

    epics = parse(stories_path.read_text(encoding="utf-8"))
    all_stories = [(s, e) for e in epics for s in e.stories]
    if not all_stories:
        sys.exit("No user stories found. Is this the right file?")

    mvp = sum(1 for s, _ in all_stories if s.priority == "MVP")
    acs = sum(len(s.criteria) for s, _ in all_stories)
    print(f"Found {len(epics)} epics, {len(all_stories)} stories ({mvp} MVP, {len(all_stories) - mvp} V2), {acs} acceptance criteria.\n")

    if args.dry_run:
        preview = stories_path.parent / "backlog-preview"
        preview.mkdir(exist_ok=True)
        for s, e in all_stories:
            print(f"  [{s.priority:3}] {issue_title(s):55} {e.label:40} {len(s.criteria)} ACs")
            (preview / f"{s.id}.md").write_text(f"# {issue_title(s)}\n\n{issue_body(s, e, args.repo)}", encoding="utf-8")
        print(f"\nDry run: nothing was created. Issue bodies were written to {preview} so you can check them.")
        return

    ensure_gh_ready(args.repo)

    print("Labels and milestones:")
    ensure_labels(args.repo, epics)
    ensure_milestones(args.repo)

    project_number = ensure_project(args.repo.split("/")[0]) if args.project else None

    print("\nIssues:")
    existing = existing_issues(args.repo)
    created = skipped = 0
    for s, e in all_stories:
        if s.id in existing:
            url = existing[s.id]
            skipped += 1
            print(f"  skip      {issue_title(s)} (already exists)")
        else:
            url = create_issue(args.repo, s, e)
            created += 1
            print(f"  created   {issue_title(s)}  {url}")
            time.sleep(1)  # stay well under GitHub's content-creation rate limit
        if project_number:
            try:
                gh("project", "item-add", project_number, "--owner", args.repo.split("/")[0], "--url", url)
            except RuntimeError as err:
                print(f"  warning   couldn't add {s.id} to the project: {err}")

    print(f"\nDone: {created} issues created, {skipped} already existed.")
    print(f"Issues:     https://github.com/{args.repo}/issues")
    print(f"Milestones: https://github.com/{args.repo}/milestones")
    if project_number:
        print(f"Project:    https://github.com/users/{args.repo.split('/')[0]}/projects/{project_number}")
        print("Tip: on the project, add a Board view grouped by Status, and link the project to the repo (project ⋯ menu > Settings > Manage access).")


if __name__ == "__main__":
    main()
