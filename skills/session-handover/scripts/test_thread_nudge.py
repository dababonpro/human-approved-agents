# Part of the Human-Approved Agent Playbook by DababonPro IT Solutions.
# Copyright (c) 2026 DababonPro IT Solutions. MIT licence; full text in the LICENSE file in this skill's folder.
"""Tests for thread_nudge.py and session_digest.py. Run from the repository root:

    python -m unittest discover -s skills/session-handover/scripts -p "test_*.py"

The price table and cache settings are fixed here, so editing them in thread_nudge.py does not change a result.
The session ids, paths and prompts are made up.
"""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import session_digest  # noqa: E402
import thread_nudge as nudge  # noqa: E402

T0 = datetime(2026, 12, 15, 6, 0, tzinfo=timezone.utc)


def reply(tokens, when=T0, model="claude-fable-5-2", side=False):
    return json.dumps({"type": "assistant", "isSidechain": side, "timestamp": when.isoformat().replace("+00:00", "Z"),
                       "message": {"model": model, "content": [{"type": "text", "text": "done"}],
                                   "usage": {"input_tokens": 10, "cache_read_input_tokens": tokens - 10, "cache_creation_input_tokens": 0}}})


class ThreadNudgeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.transcript = self.tmp / "s.jsonl"
        for name, value in (("STATE", self.tmp / "state"), ("INPUT_PRICE", [("fable", 8.0), ("opus", 4.0)]),
                            ("CACHE_MINUTES", 60), ("CACHE_WRITE_MULTIPLIER", 2.0)):
            patcher = mock.patch.object(nudge, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, *lines):
        self.transcript.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return {"session_id": "abc12345-x", "transcript_path": str(self.transcript)}

    def test_stop_warns_once_per_200k_band(self):
        stop = {**self.write(reply(120_000)), "hook_event_name": "Stop"}
        self.assertEqual(nudge.decide(stop), {})
        self.write(reply(260_000), reply(5_000, side=True))
        first = nudge.decide(stop)
        self.assertIn("about 260k tokens", first["systemMessage"])
        self.assertIn("$4.16", first["systemMessage"])
        self.assertNotIn("decision", first)
        self.assertEqual(nudge.decide(stop), {})
        self.write(reply(410_000))
        self.assertIn("410k", nudge.decide(stop)["systemMessage"])
        self.assertEqual(nudge.decide({**stop, "stop_hook_active": True}), {})

    def test_stop_reports_growth_again_after_a_compaction(self):
        stop = {**self.write(reply(450_000)), "hook_event_name": "Stop"}
        self.assertTrue(nudge.decide(stop))
        self.write(reply(90_000))
        self.assertEqual(nudge.decide(stop), {})
        self.write(reply(210_000))
        self.assertTrue(nudge.decide(stop))

    def test_idle_big_thread_is_held_once(self):
        ask = {**self.write(reply(400_000, model="claude-opus-5-5")), "hook_event_name": "UserPromptSubmit", "prompt": "continue"}
        later = T0 + timedelta(hours=3, minutes=20)
        held = nudge.decide(ask, later)
        self.assertEqual(held["decision"], "block")
        for part in ("idle for 3h 20m", "$3.20", "handover from session abc12345"):
            self.assertIn(part, held["reason"])
        self.assertEqual(nudge.decide(ask, later), {})

    def test_prompts_that_pass(self):
        ask = {**self.write(reply(400_000)), "hook_event_name": "UserPromptSubmit", "prompt": "continue"}
        self.assertEqual(nudge.decide(ask, T0 + timedelta(minutes=59)), {})
        self.assertEqual(nudge.decide({**ask, "prompt": "/compact"}, T0 + timedelta(hours=5)), {})
        small = {**self.write(reply(149_000)), "hook_event_name": "UserPromptSubmit", "prompt": "hi"}
        self.assertEqual(nudge.decide(small, T0 + timedelta(hours=5)), {})
        missing = {"hook_event_name": "Stop", "session_id": "x", "transcript_path": str(self.tmp / "missing.jsonl")}
        self.assertEqual(nudge.decide(missing), {})
        self.assertEqual(nudge.decide("not a dict"), {})

    def test_a_model_missing_from_the_price_table_gets_no_dollar_figure(self):
        stop = {**self.write(reply(260_000, model="some-other-model")), "hook_event_name": "Stop"}
        message = nudge.decide(stop)["systemMessage"]
        self.assertIn("about 260k tokens", message)
        self.assertNotIn("$", message)


class SessionDigestTest(unittest.TestCase):
    def test_digest_keeps_prompts_files_and_commits_and_drops_tool_output(self):
        rows = [
            {"type": "user", "cwd": "/work/repo", "gitBranch": "main", "timestamp": "2026-12-15T06:00:00Z", "message": {"content": "Build the thing"}},
            {"type": "assistant", "timestamp": "2026-12-15T06:01:00Z", "message": {"model": "claude-opus-5-5", "usage": {"input_tokens": 5, "cache_read_input_tokens": 99_995},
                "content": [{"type": "text", "text": "Built it."},
                            {"type": "tool_use", "name": "Write", "input": {"file_path": "/work/repo/a.py"}},
                            {"type": "tool_use", "name": "Bash", "input": {"command": "cd /work/repo && git commit -m 'add a' && echo ok"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "PRIVATE TOOL OUTPUT"}]}},
            {"type": "user", "isSidechain": True, "message": {"content": "subagent brief"}},
            {"type": "user", "message": {"content": "<system-reminder>noise</system-reminder>"}},
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "proj" / "abcdef1234.jsonl"
            path.parent.mkdir()
            path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            self.assertEqual(session_digest.find("abcdef12", None, Path(folder)), path)
            text = session_digest.digest(path)
        for part in ("Build the thing", "Built it.", "/work/repo/a.py", "git commit -m 'add a'", "about 100k tokens", "Folder: /work/repo"):
            self.assertIn(part, text)
        for part in ("PRIVATE", "subagent brief", "noise"):
            self.assertNotIn(part, text)


if __name__ == "__main__":
    unittest.main()
