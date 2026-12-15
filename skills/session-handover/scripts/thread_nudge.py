#!/usr/bin/env python3
# Part of the Human-Approved Agent Playbook by DababonPro IT Solutions.
# Copyright (c) 2026 DababonPro IT Solutions. MIT licence; full text in the LICENSE file in this skill's folder.
"""Claude Code hook: warn the user when a thread has grown expensive to keep using.

Every message sends the whole thread again. Once the prompt cache has expired, the next message writes
all of it to the cache again at the cache-write rate. This hook says so at the two moments a handover is
still useful:

- Stop: when the thread first passes 200k tokens, and again at each further 200k, it shows a one-line
  warning ({"systemMessage": ...}). It never makes the model continue.
- UserPromptSubmit: when the thread holds 150k tokens or more and has been idle for CACHE_MINUTES or
  more, it holds the message once ({"decision": "block", "reason": ...}). Sending again goes through.
  Slash commands always go through.

It reads only token counts, the model name and the time of the last reply from the end of the transcript.
State is one small file per session under ~/.claude/thread-nudge/ (or $THREAD_NUDGE_STATE). Any error
lets the prompt through. Standard library only (Python 3.10+).

Sources, vendor documentation read 15 December 2026:
- Hook input and output fields: https://code.claude.com/docs/en/hooks
- Cache lifetimes and write multipliers: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Which lifetime Claude Code uses: https://code.claude.com/docs/en/prompt-caching
- Prices: https://platform.claude.com/docs/en/about-claude/pricing
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---- Settings you may need to edit -------------------------------------------------------------------

# How long Claude Code keeps the main conversation's cache. One hour on a subscription within plan usage;
# five minutes with an API key, a cloud provider or usage past the plan limit. Set both lines to match:
# 60 and 2.0 for the one-hour cache, 5 and 1.25 for the five-minute cache.
CACHE_MINUTES = 60
CACHE_WRITE_MULTIPLIER = 2.0

# Base input price in US dollars per million tokens, from the pricing page as read on 15 December 2026.
# Prices change: check the page and edit this table. The first entry whose text is in the model name wins,
# so keep specific names above general ones. A model that matches nothing gets a warning with no dollar
# figure. On a subscription the figure is what the same tokens would cost at API list price, not a bill.
PRICES_READ = "15 December 2026"
INPUT_PRICE = [
    ("fable-5-2", 8.0),
    ("mythos-5-2", 8.0),
    ("fable", 10.0),
    ("mythos", 10.0),
    ("opus-5-5", 4.0),
    ("opus-4-1", 15.0),
    ("opus", 5.0),
    ("sonnet-4", 3.0),
    ("sonnet", 2.0),
    ("haiku-5-5", 0.50),  # its price for prompts over 100k tokens, the only size this hook reports
    ("haiku", 1.0),
]

BAND = 200_000         # Stop warns each time the thread crosses a multiple of this many tokens
IDLE_TOKENS = 150_000  # the idle hold applies only to threads at least this large

# ------------------------------------------------------------------------------------------------------

CONFIG = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
STATE = Path(os.environ.get("THREAD_NUDGE_STATE") or CONFIG / "thread-nudge")
TAIL_BYTES = 8_000_000


def last_reply(transcript: Path) -> tuple[int, str, datetime] | None:
    """(context tokens, model, time) of the newest main-thread reply near the end of the transcript."""
    try:
        with transcript.open("rb") as handle:
            handle.seek(0, 2)
            size = handle.tell()
            handle.seek(max(0, size - TAIL_BYTES))
            tail = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return None
    for line in reversed(tail.splitlines()):
        if '"usage"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        message = row.get("message") or {}
        usage = message.get("usage")
        if row.get("type") != "assistant" or row.get("isSidechain") or not isinstance(usage, dict) or message.get("model") == "<synthetic>":
            continue
        try:
            when = datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        tokens = sum(int(usage.get(key) or 0) for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        return tokens, str(message.get("model") or ""), when
    return None


def rewrite_cost(tokens: int, model: str) -> float | None:
    """Dollars to write the whole thread to the cache again, or None when the model is not in the table."""
    price = next((value for key, value in INPUT_PRICE if key in model), None)
    return None if price is None else tokens * price * CACHE_WRITE_MULTIPLIER / 1_000_000


def _money(cost: float | None) -> str:
    return "" if cost is None else f", about ${cost:.2f} at API list price"


def _load(session: str) -> dict:
    try:
        data = json.loads((STATE / f"{session}.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(session: str, data: dict) -> None:
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        (STATE / f"{session}.json").write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass


def _idle(minutes: float) -> str:
    hours, rest = divmod(int(minutes), 60)
    if hours >= 48:
        return f"{hours // 24} days"
    return f"{hours}h {rest:02d}m" if hours else f"{rest}m"


def decide(payload: dict, now: datetime | None = None) -> dict:
    if not isinstance(payload, dict):
        return {}
    event = payload.get("hook_event_name")
    session = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or ""))
    transcript = payload.get("transcript_path")
    if event not in ("Stop", "UserPromptSubmit") or not session or not transcript:
        return {}
    found = last_reply(Path(transcript))
    if found is None:
        return {}
    tokens, model, when = found
    money = _money(rewrite_cost(tokens, model))
    size = f"about {round(tokens / 1000)}k tokens"
    state = _load(session)

    if event == "Stop":
        if payload.get("stop_hook_active"):
            return {}
        band = tokens // BAND
        warned = state.get("warned", 0)
        if band == warned:
            return {}
        state["warned"] = band  # also lowers it after a compaction, so growth is reported again
        _save(session, state)
        if band < warned:
            return {}
        return {"systemMessage": (
            f"Thread size: {size} ({model}). Every new message re-reads all of it, and coming back after "
            f"{CACHE_MINUTES} minutes idle rewrites it{money}. Before you leave this thread for a while, ask for "
            "a handover and continue in a new session."
        )}

    prompt = str(payload.get("prompt") or "").lstrip()
    now = now or datetime.now(timezone.utc)
    minutes = (now - when).total_seconds() / 60
    stamp = when.isoformat()
    if prompt.startswith("/") or tokens < IDLE_TOKENS or minutes < CACHE_MINUTES or state.get("idle") == stamp:
        return {}
    state["idle"] = stamp
    _save(session, state)
    return {"decision": "block", "reason": (
        f"This thread has been idle for {_idle(minutes)} and holds {size} ({model}). Continuing here rewrites "
        f"all of it first{money}. Cheaper: open a new session in this folder and say "
        f'"handover from session {session[:8]}". To continue here anyway, send your message again.'
    )}


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        result = decide(payload)
    except Exception:
        return 0
    if result:
        sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
