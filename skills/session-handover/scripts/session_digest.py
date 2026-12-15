#!/usr/bin/env python3
# Part of the Human-Approved Agent Playbook by DababonPro IT Solutions.
# Copyright (c) 2026 DababonPro IT Solutions. MIT licence; full text in the LICENSE file in this skill's folder.
"""Print a short digest of one Claude Code session, so a new session can write its handover note
without loading the old thread.

    python session_digest.py --session <id or its first 8 or more characters> [--max-chars 16000]
    python session_digest.py --latest --cwd /path/to/the/project

It reads the transcript under ~/.claude/projects (or $CLAUDE_CONFIG_DIR/projects) and prints: where the
session ran, its size, what the user asked (the first prompt and the most recent ones), the last replies,
the files it wrote and the commits, pushes and pull requests it made. Tool results, images and subagent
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
from pathlib import Path

PROJECTS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
_SHIP = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(?:commit|push|merge)\b[^\n;&|]*|\bgh\s+pr\s+(?:create|merge)\b[^\n;&|]*", re.IGNORECASE)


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
        return "\n".join(str(b.get("text", "")) for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def digest(path: Path, max_chars: int = 16000) -> str:
    prompts, replies, files, shipped = [], [], [], []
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
            message = row.get("message") or {}
            cwd = row.get("cwd") or cwd
            branch = row.get("gitBranch") or branch
            last = row.get("timestamp") or last
            if row.get("type") == "user":
                text = _text(message.get("content")).strip()
                if text and not text.startswith("<") and not row.get("isCompactSummary"):
                    prompts.append(text)
            elif row.get("type") == "assistant":
                usage = message.get("usage")
                if isinstance(usage, dict) and message.get("model") != "<synthetic>":
                    model = message.get("model") or model
                    context = sum(int(usage.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                text = _text(message.get("content")).strip()
                if text:
                    replies.append(text)
                for block in message.get("content") or []:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    args = block.get("input") if isinstance(block.get("input"), dict) else {}
                    if block.get("name") in ("Write", "Edit", "NotebookEdit") and args.get("file_path"):
                        name = str(args["file_path"])
                        if name not in files:
                            files.append(name)
                    command = args.get("command")
                    if isinstance(command, str):
                        shipped += [m.group(0).strip()[:160] for m in _SHIP.finditer(command)]

    def clip(text: str, n: int) -> str:
        text = text.strip()
        return text if len(text) <= n else text[:n].rstrip() + " [...]"

    budget = max(2000, max_chars)
    out = [
        f"# Session digest: {path.stem}",
        f"- Folder: {cwd or '?'}  Branch: {branch or '?'}",
        f"- Last activity: {last or '?'}  Model: {model or '?'}  Context at the end: about {context // 1000}k tokens",
        f"- Prompts from the user: {len(prompts)}",
        "",
        "## First request",
        clip(prompts[0], budget // 8) if prompts else "(none)",
        "",
        "## Most recent requests (oldest first)",
    ]
    out += [f"- {clip(p, budget // 16)}" for p in prompts[1:][-8:]] or ["(none)"]
    out += ["", "## Last replies (oldest first)"]
    out += [clip(r, budget // 6) + "\n" for r in replies[-3:]] or ["(none)"]
    out += ["## Files written or edited"] + ([f"- {f}" for f in files[-60:]] or ["(none)"])
    out += ["", "## Commits, pushes and pull requests"] + ([f"- `{s}`" for s in shipped[-25:]] or ["(none)"])
    return "\n".join(out)[: budget * 2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--session")
    parser.add_argument("--latest", action="store_true")
    parser.add_argument("--cwd")
    parser.add_argument("--max-chars", type=int, default=16000)
    args = parser.parse_args(argv)
    if not args.session and not args.latest:
        parser.error("give --session or --latest")
    path = find(args.session, args.cwd)
    if path is None:
        print("No single transcript matches. Give a longer --session prefix, or --latest with --cwd.", file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(digest(path, args.max_chars))
    return 0


if __name__ == "__main__":
    sys.exit(main())
