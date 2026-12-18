#!/usr/bin/env python3
# Part of the Human-Approved Agent Playbook by DababonPro IT Solutions.
# Copyright (c) 2026 DababonPro IT Solutions. MIT licence; full text in the LICENSE file in this skill's folder.
"""Print a short digest of one Claude Code session, so a new session can write its handover note
without loading the old thread.

    python session_digest.py --session <id or its first 8 or more characters> [--max-chars 16000]
    python session_digest.py --latest --cwd /path/to/the/project

It reads the transcript under ~/.claude/projects (or $CLAUDE_CONFIG_DIR/projects) and prints: where the
session ran, its size, what the user asked (the first prompt and the most recent ones), the last replies,
attempted file edits and attempted Git or pull request commands. Tool results, images and subagent
threads are left out. The digest can still hold anything the user or the agent typed, so read it before
you paste it anywhere. Standard library only (Python 3.10+).

The transcript location is in the vendor documentation, read 15 December 2026:
https://code.claude.com/docs/en/claude-directory. How a folder path becomes a folder name there (every
character that is not a letter or digit becomes "-") is what we observed, not a documented rule, so
--cwd may stop matching; --session does not depend on it.
"""
import argparse
import json
import os
import re
import sys
from collections import deque
from pathlib import Path

PROJECTS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
# Keep the operation name only, apart from short, simple commit subjects.
_SHIP = re.compile(
    r"\bgit\s+(?:-C\s+\S+\s+)?(?P<git>commit|push|merge)\b"
    r"|\bgh\s+pr\s+(?P<pr>create|merge)\b", re.IGNORECASE,
)
_SUBJECT = re.compile(r"""[ \t]+-m[ \t]+(['"])[\w .,!?()-]{1,120}\1""")


def _operations(command: str):
    for match in _SHIP.finditer(command):
        if match["pr"]:
            yield "gh pr " + match["pr"].lower()
        else:
            verb = match["git"].lower()
            subject = _SUBJECT.match(command, match.end()) if verb == "commit" else None
            yield "git " + verb + (subject[0] if subject else "")


def find(session: str | None, cwd: str | None, projects: Path = PROJECTS) -> Path | None:
    files = [p for p in projects.glob("*/*.jsonl")]
    if session:
        hits = [p for p in files if p.stem.startswith(session)]
        return hits[0] if len(hits) == 1 else None
    if cwd:
        folder = projects / re.sub(r"[^A-Za-z0-9]", "-", cwd.rstrip("/\\"))
        files = [p for p in files if p.parent == folder]
    return max(files, key=lambda p: p.stat().st_mtime, default=None)


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))
    return ""


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] if limit <= 6 else text[:limit - 6].rstrip() + " [...]"


def _recent(items, limit: int) -> str:
    """Divide space across entries, preferring newer ones under tight limits."""
    if not items:
        return _clip("(none)", limit)
    chosen = list(items)[-max(1, limit // 48):]
    per_item = max(0, (limit + 1) // len(chosen) - 3)
    return "\n".join("- " + _clip(item, per_item) for item in chosen)[:limit]


def digest(path: Path, max_chars: int = 16000) -> str:
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    prompts, replies = deque(maxlen=8), deque(maxlen=3)
    files, commands = deque(maxlen=60), deque(maxlen=25)
    first, prompt_count = "", 0
    cwd = branch = model = ""
    context = 0
    last = ""
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict) or row.get("isSidechain") or row.get("isMeta"):
                continue
            message = row.get("message")
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if not isinstance(content, (str, list)):
                continue
            cwd = row.get("cwd") or cwd
            branch = row.get("gitBranch") or branch
            last = row.get("timestamp") or last
            if row.get("type") == "user":
                text = _text(content).strip()
                if text and not text.startswith("<") and not row.get("isCompactSummary"):
                    prompt_count += 1
                    if prompt_count == 1:
                        first = _clip(text, max_chars)
                    else:
                        prompts.append(_clip(text, max_chars))
            elif row.get("type") == "assistant":
                usage = message.get("usage")
                if isinstance(usage, dict) and message.get("model") != "<synthetic>":
                    model = message.get("model") or model
                    counts = [usage.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")]
                    if all(isinstance(n, int) and n >= 0 for n in counts):
                        context = sum(counts)
                text = _text(content).strip()
                if text:
                    replies.append(_clip(text, max_chars))
                if not isinstance(content, list):
                    continue
                for block in content:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    args = block.get("input") if isinstance(block.get("input"), dict) else {}
                    if block.get("name") in ("Write", "Edit", "NotebookEdit") and args.get("file_path"):
                        name = _clip(str(args["file_path"]), max_chars)
                        if name in files:
                            files.remove(name)
                        files.append(name)
                    command = args.get("command")
                    if isinstance(command, str):
                        commands.extend(_operations(command))

    header = "\n".join([
        f"# Session digest: {path.stem}",
        f"- Folder: {cwd or '?'}  Branch: {branch or '?'}",
        f"- Last activity: {last or '?'}  Model: {model or '?'}  Context at the end: about {context // 1000}k tokens",
        f"- Prompts from the user: {prompt_count}",
    ])
    sections = [
        ("First request", [first] if first else [], 15),
        ("Most recent requests (oldest first)", prompts, 25),
        ("Last replies (oldest first)", replies, 30),
        ("File edits attempted", files, 20),
        ("Git and pull request commands attempted", commands, 10),
    ]
    # Reserve space for the labels before allocating content to each section.
    header = _clip(header, max(100, max_chars // 4))
    out = [header]
    available = max(0, max_chars - len(header) - sum(len(title) + 6 for title, _, _ in sections))
    for title, items, weight in sections:
        out.append(f"\n\n## {title}\n")
        out.append(_recent(items, available * weight // 100))
    return "".join(out)[:max_chars]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--session")
    parser.add_argument("--latest", action="store_true")
    parser.add_argument("--cwd")
    parser.add_argument("--max-chars", type=int, default=16000)
    args = parser.parse_args(argv)
    if not args.session and not args.latest:
        parser.error("give --session or --latest")
    if args.max_chars < 1:
        parser.error("--max-chars must be positive")
    path = find(args.session, args.cwd)
    if path is None:
        print("No single transcript matches. Give a longer --session prefix, or --latest with --cwd.", file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    result = digest(path, args.max_chars)
    sys.stdout.write(result + ("\n" if len(result) < args.max_chars else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
