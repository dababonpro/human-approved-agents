# Part of the Human-Approved Agent Playbook by DababonPro IT Solutions.
# Copyright (c) 2026 DababonPro IT Solutions. MIT licence; full text in the LICENSE file in this skill's folder.
"""Exercise the handover budget using synthetic local transcripts."""
import json
import tempfile
import unittest
from pathlib import Path

import session_digest


class DigestTest(unittest.TestCase):
    def render(self, rows, limit=16000):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.jsonl"
            path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
            return session_digest.digest(path, limit)

    def test_recent_windows_and_totals(self):
        rows = []
        for n in range(100):
            rows.append({"type": "user", "message": {"content": f"request-{n:03d}"}})
            rows.append({"type": "assistant", "message": {"content": [
                {"type": "text", "text": f"answer-{n:03d}"},
                {"type": "tool_use", "name": "Edit", "input": {"file_path": f"item-{n:03d}"}},
                {"type": "tool_use", "name": "Bash", "input": {"command": f"git commit -m 'change-{n:03d}'"}},
            ]}})
        text = self.render(rows)
        for item in ("user: 100", "request-000", "request-092", "request-099", "answer-097",
                     "item-040", "item-099", "change-075", "change-099"):
            self.assertIn(item, text)
        for item in ("request-091", "answer-096", "item-039", "change-074"):
            self.assertNotIn(item, text)

    def test_hard_limit_retains_recent_work_across_sections(self):
        rows = [{"type": "user", "message": {"content": "goal " + "x" * 5000}},
                {"type": "user", "message": {"content": "latest " + "x" * 5000}},
                {"type": "assistant", "message": {"content": [
                    {"type": "text", "text": "reply " + "y" * 5000},
                    {"type": "tool_use", "name": "Edit", "input": {"file_path": "target.py"}},
                    {"type": "tool_use", "name": "Bash", "input": {"command": "git push origin main"}},
                ]}}]
        for limit in (1, 64, 500, 1000, 2000, 16000):
            text = self.render(rows, limit)
            self.assertLessEqual(len(text), limit)
            if limit >= 1000:
                for item in ("goal", "latest", "reply", "target.py", "git push"):
                    self.assertIn(item, text)

    def test_malformed_rows_and_command_arguments(self):
        rows = [None, {"message": "bad"}, {"type": "assistant", "message": {"content": 7}},
                {"type": "assistant", "message": {"usage": {"input_tokens": "bad"}, "content": [
                    {"type": "tool_use", "input": {"command":
                        "git -C local-path push private-remote hidden-branch && gh pr create --body hidden-body"}},
                    {"type": "tool_use", "input": {"command": "git commit -m 'add a' --author hidden-author"}},
                ]}}]
        text = self.render(rows)
        for item in ("commands attempted", "git push", "gh pr create", "git commit -m 'add a'"):
            self.assertIn(item, text)
        for item in ("hidden", "private-remote", "local-path"):
            self.assertNotIn(item, text)
