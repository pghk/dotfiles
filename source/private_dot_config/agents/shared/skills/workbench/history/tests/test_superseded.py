"""Behavior of scripts/superseded.py against fixture repositories.

Run from the directory above: python3 -m unittest discover -s tests
"""
import unittest

from fixture import RepoTest


class SupersededTest(RepoTest):
    def pairs(self):
        code, out = self.run_script("superseded.py", self.base)
        self.assertEqual(code, 0, out)
        return out["pairs"]

    def test_pairs_a_commit_with_the_later_commit_that_rewrites_its_lines(self):
        added = self.commit("add rule", {"a": "x\ny\nz\n"})
        self.commit("add heading above", {"a": "heading\nx\ny\nz\n"})
        rewrote = self.commit("correct rule", {"a": "heading\nx\nY\nz\n"})

        self.assertEqual(self.pairs(), [{
            "superseded": {"sha": added[:10], "subject": "add rule"},
            "by": {"sha": rewrote[:10], "subject": "correct rule"},
            "removed": 0, "replaced": 1, "paths": ["a"], "whole_commit": True,
        }])

    def test_counts_every_rewritten_line_across_separate_places_in_a_file(self):
        self.commit("add rules", {"a": "v\nw\nx\ny\nz\n"})
        self.commit("correct two rules", {"a": "V\nw\nx\ny\nZ\n"})

        [pair] = self.pairs()

        self.assertEqual((pair["replaced"], pair["whole_commit"]), (2, True))

    def test_pairs_lines_rewritten_while_their_file_is_renamed(self):
        self.commit("add rules", {"a": "v\nw\nx\ny\nz\n"})
        self.git("mv", "a", "c")
        self.commit("rename and correct", {"c": "v\nw\nX\ny\nz\n"})

        [pair] = self.pairs()

        self.assertEqual((pair["superseded"]["subject"], pair["replaced"], pair["paths"]), ("add rules", 1, ["a"]))

    def test_reads_the_range_ending_at_the_given_head(self):
        self.commit("try experiment", {"a": "x\ny\n"})
        self.commit("abandon experiment", {"a": "x\n"})
        self.commit("later", {"a": "X\n"})

        code, out = self.run_script("superseded.py", self.base, "--head", "HEAD~1")

        self.assertEqual([p["by"]["subject"] for p in out["pairs"]], ["abandon experiment"])

    def test_counts_lines_deleted_outright_as_removed(self):
        self.commit("try experiment", {"a": "x\ny\n"})
        self.commit("abandon experiment", {"a": "x\n"})

        [pair] = self.pairs()

        self.assertEqual((pair["removed"], pair["replaced"]), (1, 0))

    def test_pairs_a_file_the_range_creates_with_the_commit_that_deletes_it(self):
        self.commit("add plan", {"plan.md": "one\ntwo\n"})
        self.commit("retire plan", delete=["plan.md"])

        [pair] = self.pairs()

        self.assertEqual((pair["superseded"]["subject"], pair["by"]["subject"], pair["removed"], pair["paths"]),
                         ("add plan", "retire plan", 2, ["plan.md"]))

    def test_forms_no_pair_for_lines_that_predate_the_range(self):
        self.commit("edit old line", {"base": "one\nTWO\nthree\n"})
        self.commit("edit it again", {"base": "one\nTWO\nTHREE\n"})

        self.assertEqual(self.pairs(), [])

    def test_a_commit_that_changes_anything_else_is_not_whole(self):
        self.commit("add rule", {"a": "x\ny\n"})
        self.commit("correct rule and add another", {"a": "x\nY\n", "b": "1\n"})

        [pair] = self.pairs()

        self.assertFalse(pair["whole_commit"])

    def test_a_commit_that_also_adds_lines_is_not_whole(self):
        self.commit("add rule", {"a": "x\ny\n"})
        self.commit("correct rule and add heading", {"a": "heading\nx\nY\n"})

        [pair] = self.pairs()

        self.assertFalse(pair["whole_commit"])

    def test_a_commit_that_rewrites_older_lines_too_is_not_whole(self):
        self.commit("add rule", {"a": "x\ny\n"})
        self.commit("correct rule and old line", {"a": "x\nY\n", "base": "ONE\ntwo\nthree\n"})

        [pair] = self.pairs()

        self.assertFalse(pair["whole_commit"])

    def test_pairs_each_earlier_commit_a_later_commit_takes_lines_from(self):
        self.commit("add first", {"b": "x\n"})
        self.commit("add second", {"a": "y\n"})
        self.commit("rewrite both", {"a": "Y\n", "b": "X\n"})

        self.assertEqual([(p["superseded"]["subject"], p["paths"], p["whole_commit"]) for p in self.pairs()],
                         [("add first", ["b"], False), ("add second", ["a"], False)])


if __name__ == "__main__":
    unittest.main()
