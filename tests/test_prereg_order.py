"""The plan commits linked in examples/injection/README.md prove each plan was pushed before its runs. They must stay
reachable from the checked out history, so deleting a working branch cannot break the proof links."""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class PlanCommits(unittest.TestCase):
    def test_linked_plan_commits_are_ancestors_of_head(self):
        text = (ROOT / "examples/injection/README.md").read_text(encoding="utf-8")
        shas = re.findall(r"[Pp]lan \d is\s+\[[0-9a-f]{7}\]\(https://github\.com/sdamianiw/valid-evals/commit/([0-9a-f]{40})\)",
                          text)
        self.assertEqual(len(shas), 5, "expected links to plans 1 to 5")
        for sha in shas:
            r = subprocess.run(["git", "merge-base", "--is-ancestor", sha, "HEAD"], cwd=ROOT, capture_output=True)
            self.assertEqual(r.returncode, 0, f"plan commit {sha[:7]} is not in the history of HEAD")


if __name__ == "__main__":
    unittest.main()
