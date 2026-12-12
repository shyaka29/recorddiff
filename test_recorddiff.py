from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from recorddiff import compare, load_snapshot, main


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.previous = Path(folder.name) / "before.json"
        self.current = Path(folder.name) / "after.json"

    def report(self, before, after):
        self.previous.write_text(before, encoding="utf-8")
        self.current.write_text(after, encoding="utf-8")
        return compare(load_snapshot(self.previous, "id"), load_snapshot(self.current, "id"), "id")

    def test_detects_additions_removals_and_null_field_removal(self):
        result = self.report(
            '[{"id":1,"a":null},{"id":2}]',
            '[{"id":1},{"id":3}]',
        )
        self.assertEqual({"added": 1, "removed": 1, "changed": 1, "unchanged": 0}, result["counts"])
        self.assertEqual({"operation": "removed", "before": None}, result["changed"][0]["fields"]["a"])

    def test_type_sensitive_comparison_ignores_object_member_order(self):
        result = self.report(
            '[{"id":1,"data":{"x":1,"y":true}},{"id":"1"}]',
            '[{"id":"1"},{"id":1,"data":{"y":true,"x":true}}]',
        )
        self.assertEqual(1, result["counts"]["changed"])
        self.assertEqual(1, result["counts"]["unchanged"])

    def test_rejects_ambiguous_and_nonfinite_input(self):
        for content in (
            '[{"id":1},{"id":1}]', '[{"id":true}]', '[{"id":1,"id":2}]', '[{"id":1,"a":1e999}]',
        ):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.report(content, "[]")

    def test_check_exit_codes(self):
        self.report('[{"id":1}]', "[]")
        args = [str(self.previous), str(self.current), "--check"]
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(1, main(args))
            self.assertEqual(0, main([str(self.previous), str(self.previous), "--check"]))
            self.assertEqual(2, main(["missing.json", str(self.current)]))
