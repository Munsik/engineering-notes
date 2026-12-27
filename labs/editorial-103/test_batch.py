"""Exercise the coordinator and editorial coverage checks with synthetic files."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from batch import reserve, check
from project_review import outstanding, CODES, coverage_gaps


class BatchTests(unittest.TestCase):
    def test_race(self):
        with TemporaryDirectory() as tmp:
            lock = Path(tmp) / "lease"
            def run(i):
                try:
                    return reserve(lock, "rev", ["a", "b"], {"a", "b"})
                except FileExistsError:
                    return None
            with ThreadPoolExecutor(4) as pool:
                winner, = [r for r in pool.map(run, range(8)) if r]
            check(winner, winner["owner"], "rev")
            with self.assertRaises(ValueError):
                check(winner, "other", "rev")
            with self.assertRaises(ValueError):
                check(winner, winner["owner"], "changed")
            for bad in ([], ["a", "a"], ["c"]):
                with self.assertRaises(ValueError):
                    reserve(lock, "rev", bad, {"a", "b"})

    def test_gap_counts_include_missing_and_stale_pairs_once(self):
        matrix = [dict(slug=s, ko_sha256="ko", en_sha256="en") for s in "abcd"]
        rows = [dict(pair, **dict.fromkeys(CODES, "E")) for pair in matrix[1:]]
        rows[0].update(en_sha256="old", V05="P")
        rows[1].update(V07="P", V09="P")
        self.assertEqual(list(coverage_gaps(matrix, rows[::-1])), [
            ("a", "missing", tuple(CODES)), ("b", "stale", tuple(CODES)),
            ("c", "current", ("V07", "V09")), ("d", "current", ()),
        ])

    def test_review(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            pair = dict(slug="a", ko_sha256="ko", en_sha256="en")
            row = dict(pair, evidence="a.md", **dict.fromkeys(CODES, "E"))
            self.assertEqual(outstanding([pair], [], dest), {"a"})
            note = dest / "a.md"
            note.write_text("test")
            with self.assertRaises(ValueError):
                outstanding([pair], [row], dest)
            note.write_text("\n".join("- " + k + " a test record" for k in CODES))
            self.assertFalse(outstanding([pair], [row], dest))
            for diff in (dict(V05="P"), dict(ko_sha256="new"), dict(en_sha256="new")):
                self.assertEqual(outstanding([pair], [dict(row, **diff)], dest), {"a"})
            for bad in ([row, row], [dict(row, V01="N")], [dict(row, slug="unknown")]):
                with self.assertRaises(ValueError):
                    outstanding([pair], bad, dest)


if __name__ == "__main__":
    unittest.main()
