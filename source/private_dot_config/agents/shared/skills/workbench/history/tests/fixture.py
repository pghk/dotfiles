"""A throwaway repository with one base commit, for exercising the scripts."""
import json
import os
import subprocess
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")


class RepoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Committer")
        self.git("config", "user.email", "c@example.com")
        self.base = self.commit("base", {"base": "one\ntwo\nthree\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, subject, files=(), delete=(), author="Author <a@example.com>"):
        for path, text in dict(files).items():
            with open(os.path.join(self.repo, path), "w") as f:
                f.write(text)
        for path in delete:
            os.remove(os.path.join(self.repo, path))
        self.git("add", "-A")
        self.git("commit", "-q", "--author", author, "-m", subject)
        return self.git("rev-parse", "HEAD")

    def run_script(self, name, *args):
        """Return (exit status, parsed stdout or stderr text)."""
        r = subprocess.run(["python3", os.path.join(SCRIPTS, name), *args], cwd=self.repo,
                           capture_output=True, text=True)
        return r.returncode, json.loads(r.stdout) if r.stdout else r.stderr
