"""Behavior of scripts/prune.py against fixture repositories.

Run from the directory above: python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "prune.py")


class PruneTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Committer")
        self.git("config", "user.email", "c@example.com")
        self.base = self.commit("base", {"base": "0\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, subject, files=(), delete=(), move=None):
        for path, text in dict(files).items():
            with open(os.path.join(self.repo, path), "w") as f:
                f.write(text)
        for path in delete:
            os.remove(os.path.join(self.repo, path))
        if move:
            self.git("mv", *move)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", subject)
        return self.git("rev-parse", "HEAD")

    def prune(self):
        r = subprocess.run(["python3", SCRIPT, self.base], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(self.git("rev-parse", out["result"] + "^{tree}"), self.git("rev-parse", "HEAD^{tree}"))
        return out, self.git("log", "--reverse", "--format=%s", self.base + ".." + out["result"]).split("\n")

    def test_drops_a_commit_a_later_commit_removes(self):
        self.commit("tighten", {"base": "0\ntight\n"})
        self.commit("other", {"b": "1\n"})
        self.commit("restructure", {"base": "0\n", "c": "1\n"})

        out, subjects = self.prune()

        self.assertEqual(subjects, ["other", "restructure"])
        self.assertEqual([(d["subject"], d["reason"]) for d in out["dropped"]], [("tighten", "superseded")])

    def test_strips_a_path_created_and_deleted_inside_the_range(self):
        self.commit("plan", {"plan.md": "plan\n"})
        self.commit("work", {"a": "1\n", "plan.md": "plan\nticket done\n"})
        self.commit("retire", {"docs": "model\n"}, delete=["plan.md"])

        out, subjects = self.prune()

        self.assertEqual(out["stripped_paths"], ["plan.md"])
        self.assertEqual(subjects, ["work", "retire"])
        self.assertEqual([d["subject"] for d in out["shrunk"]], ["work", "retire"])
        self.assertEqual(self.git("show", "--name-only", "--format=", out["result"] + "~1"), "a")

    def test_keeps_a_path_whose_content_is_renamed_into_the_head(self):
        self.commit("draft", {"draft.md": "one\ntwo\nthree\nfour\n"})
        self.commit("publish", move=("draft.md", "final.md"))

        out, subjects = self.prune()

        self.assertEqual(out["stripped_paths"], [])
        self.assertEqual(subjects, ["draft", "publish"])

    def test_returns_head_when_nothing_is_pruned(self):
        head = self.commit("keep", {"a": "1\n"})

        out, _ = self.prune()

        self.assertEqual((out["result"], out["dropped"]), (head, []))


if __name__ == "__main__":
    unittest.main()
