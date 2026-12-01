"""Behavior of scripts/gather.py against fixture repositories.

Run from the directory above: python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "gather.py")


class GatherTest(unittest.TestCase):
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

    def commit(self, subject, files, author="Author <a@example.com>"):
        for path, text in files.items():
            with open(os.path.join(self.repo, path), "w") as f:
                f.write(text)
        self.git("add", "-A")
        self.git("commit", "-q", "--author", author, "-m", subject)
        return self.git("rev-parse", "HEAD")

    def gather(self, *concern):
        r = subprocess.run(["python3", SCRIPT, self.base, *concern], cwd=self.repo,
                           capture_output=True, text=True)
        return r.returncode, json.loads(r.stdout) if r.stdout else r.stderr

    def subjects(self, out):
        return [e["subject"] for e in out["order"]]

    def test_gathers_and_advances_independent_commits(self):
        self.commit("o1", {"x": "1\n"})
        c1 = self.commit("c1", {"a": "1\n"}, author="Someone <s@example.com>")
        self.commit("o2", {"y": "1\n"})
        c2 = self.commit("c2", {"a": "1\n2\n"})

        code, out = self.gather(c1, c2)

        self.assertEqual(code, 0)
        self.assertEqual(self.subjects(out), ["c1", "c2", "o1", "o2"])
        self.assertIsNone(out["advance_blocked_by"])
        self.assertEqual(self.git("rev-parse", out["result"] + "^{tree}"), self.git("rev-parse", "HEAD^{tree}"))
        self.assertEqual(self.git("log", "--reverse", "--format=%s|%an", self.base + ".." + out["result"]).split("\n"),
                         ["c1|Someone", "c2|Author", "o1|Author", "o2|Author"])
        self.assertEqual(self.git("rev-parse", "HEAD"), c2, "the branch is untouched")

    def test_moves_a_blocking_commit_before_the_block(self):
        c1 = self.commit("c1", {"a": "1\n"})
        self.commit("n", {"b": "1\n"})
        c2 = self.commit("c2", {"b": "1\n2\n"})

        code, out = self.gather(c1, c2)

        self.assertEqual(code, 0)
        self.assertEqual(self.subjects(out), ["n", "c1", "c2"])
        self.assertEqual(out["advance_blocked_by"], self.git("rev-parse", "--short=10", "HEAD~1"))

    def test_reports_a_commit_entangled_with_the_block(self):
        c1 = self.commit("c1", {"a": "1\n"})
        n = self.commit("n", {"a": "1\n2\n"})
        c2 = self.commit("c2", {"a": "1\n2\n3\n"})

        code, out = self.gather(c1, c2)

        self.assertEqual(code, 2)
        self.assertEqual((out["commit"], out["blocks"], out["conflicts_with"], out["paths"]),
                         (n[:10], c2[:10], c1[:10], ["a"]))


if __name__ == "__main__":
    unittest.main()
