import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import load_catalog, open_read_only, resolve_missing_identifier, safe_explain
from audit_visible_schema import aggregate
from score_and_report import metrics


class CommonTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "case.sqlite"
        connection = sqlite3.connect(self.path)
        connection.executescript(
            "CREATE TABLE items(id INTEGER PRIMARY KEY, visible TEXT, hidden TEXT);"
            "INSERT INTO items(visible, hidden) VALUES ('a', 'secret');"
        )
        connection.commit()
        connection.close()
        self.connection = open_read_only(self.path)
        self.catalog = load_catalog(self.connection)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def test_alias_resolves_to_physical_column(self):
        result = safe_explain(self.connection, self.catalog, "SELECT x.hidden FROM items AS x")
        self.assertTrue(result["compile_ok"])
        self.assertIn("items.hidden", result["physical_reads"])

    def test_select_star_records_hidden_column(self):
        result = safe_explain(self.connection, self.catalog, "SELECT * FROM items")
        self.assertTrue(result["compile_ok"])
        self.assertEqual(
            set(result["physical_reads"]), {"items.id", "items.visible", "items.hidden"}
        )

    def test_write_is_denied(self):
        result = safe_explain(self.connection, self.catalog, "DELETE FROM items")
        self.assertFalse(result["compile_ok"])
        self.assertIsNotNone(result["denied_write_action"])

    def test_unique_missing_column_resolution(self):
        values = resolve_missing_identifier("OperationalError: no such column: hidden", self.catalog)
        self.assertEqual(values, ["items.hidden"])

    def test_audit_aggregate_counts_cases_not_column_lists(self):
        rows = [
            {"official_correct": 1, "schema_faithful_correct": 0, "compile_ok": True,
             "hidden_physical_columns": ["items.hidden", "items.visible"]},
            {"official_correct": 1, "schema_faithful_correct": 1, "compile_ok": True,
             "hidden_physical_columns": []},
        ]
        result = aggregate(rows)
        self.assertEqual(result["official_correct_with_hidden_reads"], 1)
        self.assertEqual(result["hidden_read_prevalence_among_official_correct_pct"], 50.0)

    def test_metrics_reports_rescues_and_harms_separately(self):
        rows = [
            {"db_id": "a", "baseline_correct": 0, "arm_correct": 1,
             "baseline_schema_faithful_correct": 0, "arm_schema_faithful_correct": 1,
             "second_prompt_tokens": 10, "second_schema_tokens": 8, "schema_changed": True},
            {"db_id": "b", "baseline_correct": 1, "arm_correct": 0,
             "baseline_schema_faithful_correct": 1, "arm_schema_faithful_correct": 0,
             "second_prompt_tokens": 12, "second_schema_tokens": 9, "schema_changed": False},
            {"db_id": "b", "baseline_correct": 0, "arm_correct": 1,
             "baseline_schema_faithful_correct": 0, "arm_schema_faithful_correct": 1,
             "second_prompt_tokens": 14, "second_schema_tokens": 10, "schema_changed": True},
        ]
        result = metrics(rows, 100, "unit")
        self.assertEqual(result["wrong_to_right"], 2)
        self.assertEqual(result["right_to_wrong"], 1)
        self.assertEqual(result["net_flips"], 1)
        self.assertAlmostEqual(result["delta_ex_pp"], 100 / 3)


if __name__ == "__main__":
    unittest.main()

