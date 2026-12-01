"""Behavior of scripts/fold.py against fixture repositories.

Run from the directory above: python3 -m unittest discover -s tests
"""
import unittest

from fixture import RepoTest


class FoldTest(RepoTest):
    def fold(self, *args):
        return self.run_script("fold.py", self.base, *args)

    def log(self, result, fmt="%s"):
        return self.git("log", "--reverse", "--format=" + fmt, self.base + ".." + result).split("\n")

    def test_joins_a_later_commit_to_its_owner_past_the_commits_between(self):
        self.commit("earlier", {"c": "1\n"})
        owner = self.commit("add rule", {"a": "x\ny\n"}, author="Someone <s@example.com>")
        self.commit("unrelated", {"b": "1\n"})
        fix = self.commit("correct rule", {"a": "x\nY\n"})

        code, out = self.fold(owner, fix)

        self.assertEqual(code, 0, out)
        self.assertEqual(self.log(out["result"], "%s|%an"),
                         ["earlier|Author", "add rule|Someone", "unrelated|Author"])
        self.assertEqual(self.git("show", out["owner"] + ":a"), "x\nY")
        self.assertEqual(self.git("rev-parse", out["result"] + "^{tree}"), self.git("rev-parse", "HEAD^{tree}"))
        self.assertEqual(self.git("rev-parse", "HEAD"), fix, "the branch is untouched")

    def test_drops_an_owner_whose_change_the_fold_cancels(self):
        owner = self.commit("try experiment", {"a": "x\n"})
        self.commit("unrelated", {"b": "1\n"})
        revert = self.commit("abandon experiment", delete=["a"])

        code, out = self.fold(owner, revert)

        self.assertEqual(code, 0, out)
        self.assertEqual((self.log(out["result"]), out["owner"]), (["unrelated"], None))
        self.assertEqual(self.git("rev-parse", out["result"] + "^{tree}"), self.git("rev-parse", "HEAD^{tree}"))

    def test_reports_the_commit_that_builds_on_what_the_fold_would_move(self):
        owner = self.commit("add rule", {"a": "x\n"})
        between = self.commit("extend rule", {"a": "x\ny\n"})
        fix = self.commit("correct extension", {"a": "x\nY\n"})

        code, out = self.fold(owner, fix)

        self.assertEqual(code, 2)
        self.assertEqual(out, {"status": "entangled", "commit": fix[:10], "conflicts_with": between[:10],
                               "paths": ["a"]})

    def test_joins_several_commits_in_range_order_however_they_are_named(self):
        owner = self.commit("add rule", {"a": "x\n"})
        self.commit("unrelated", {"d": "1\n"})
        second = self.commit("add sibling rule", {"b": "y\n"})
        third = self.commit("extend sibling rule", {"b": "y\nz\n"})

        code, out = self.fold(owner, third, second, "--squash")

        self.assertEqual(code, 0, out)
        self.assertEqual(self.log(out["result"]), ["add rule", "unrelated"])
        self.assertEqual(self.git("log", "-1", "--format=%B", out["owner"]),
                         "add rule\n\nadd sibling rule\n\nextend sibling rule")
        self.assertEqual(self.git("rev-parse", out["result"] + "^{tree}"), self.git("rev-parse", "HEAD^{tree}"))

    def test_folds_within_the_range_ending_at_the_given_head(self):
        owner = self.commit("add rule", {"a": "x\n"})
        fix = self.commit("correct rule", {"a": "X\n"})
        self.commit("later", {"b": "1\n"})

        code, out = self.fold(owner, fix, "--head", fix)

        self.assertEqual(code, 0, out)
        self.assertEqual(self.log(out["result"]), ["add rule"])
        self.assertEqual(self.git("rev-parse", out["result"] + "^{tree}"), self.git("rev-parse", fix + "^{tree}"))

    def test_rejects_a_commit_that_precedes_the_owner(self):
        earlier = self.commit("earlier", {"a": "x\n"})
        owner = self.commit("owner", {"b": "y\n"})

        code, out = self.fold(owner, earlier)

        self.assertEqual(code, 1)
        self.assertIn("later than the owner", out)


if __name__ == "__main__":
    unittest.main()
