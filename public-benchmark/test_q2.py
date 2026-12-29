import contextlib
import csv
import io
import unittest
from pathlib import Path

import q2
import verify


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.sim = {
            "id": "abc", "trial": 2, "task_id": "task_004", "termination_reason": "user_stop",
            "messages": [{"role": "user", "content": "Help"}, {"role": "assistant", "content": "Done"}],
            "reward_info": {"reward": 0, "reward_basis": ["ACTION"], "db_check": {"db_match": True}},
        }
        self.label = {
            "simulation": "abc", "trial": 2, "task": "task_004", "model": "example", "reward": 0,
            "readers": ["DONE", "DONE"], "read": "FIRST REQUEST: Help\nEND OF CONVERSATION:\nAGENT: Done",
        }

    def test_failed_action_with_matching_database(self):
        row = verify.join("example", self.sim, self.label)
        self.assertEqual(row["basis"], "ACTION")
        self.assertEqual(q2.parts([row]), ([row], []))
        self.assertEqual(q2.parts([row], "reward"), ([], [row]))

    def test_missing_database_result_is_not_a_mismatch(self):
        self.sim["reward_info"]["db_check"] = None
        with self.assertRaisesRegex(ValueError, "invalid outcome"):
            verify.join("example", self.sim, self.label)

    def test_missing_or_incorrect_label(self):
        for label in [None, dict(self.label, trial=0), dict(self.label, read="Another reply")]:
            with self.assertRaises(ValueError):
                verify.join("example", self.sim, label)

    def test_stop_without_reader_label(self):
        self.sim["termination_reason"] = "max_steps"
        row = verify.join("example", self.sim, None)
        self.assertNotIn("db_match", row)
        with self.assertRaisesRegex(ValueError, "Excluded"):
            verify.join("example", self.sim, self.label)

    def test_checked_in_evidence_and_report(self):
        with Path("outcomes.csv").open() as f:
            rows = list(csv.DictReader(f))
        with self.assertRaisesRegex(ValueError, "duplicate trial"):
            verify.validate(rows + [dict(rows[0], simulation="different")])
        with self.assertRaisesRegex(ValueError, "Expected one row"):
            verify.validate(rows[1:])
        primary = [r for r in rows if r["basis"] == "DB"]
        self.assertEqual([(sum(map(q2.done, g)), len(g)) for g in q2.parts(primary)],
                         [(486, 1057), (729, 1664)])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            q2.report(rows)
        self.assertEqual(buf.getvalue(), Path("results.txt").read_text())


if __name__ == "__main__":
    unittest.main()
