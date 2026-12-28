import json
import tempfile
import unittest
from pathlib import Path

from audit_lexical_snapshot import audit


class LexicalSnapshotAuditTests(unittest.TestCase):
    def write_pair(self, directory, public, history=None):
        public_path = directory / "public.json"
        history_path = directory / "history.json"
        public_path.write_text(json.dumps(public), encoding="utf-8")
        history_path.write_text(json.dumps(history or {"events": []}), encoding="utf-8")
        return public_path, history_path

    def test_valid_public_snapshot_reports_counts_and_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            p, h = self.write_pair(Path(temp), {
                "terms": [{"id": "a", "slug": "a", "headword": "A", "stage": "forge",
                           "visibility": "approved_public", "definition": "Meaning",
                           "definitionStatus": "author_supplied", "review": {"definitionBasis": "author_supplied"}}],
                "relations": [{"source": "a", "target": "a"}],
                "versions": [{"termId": "a", "version": 1}],
            })
            result = audit(p, h)
            self.assertTrue(result["integrity"]["passed"])
            self.assertEqual(result["counts"]["terms"], 1)
            self.assertEqual(result["counts"]["relations"], 1)
            self.assertEqual(result["counts"]["definitionVersions"], 1)
            self.assertEqual(len(result["sources"]["publicSnapshotSha256"]), 64)

    def test_duplicate_identity_and_orphan_references_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            p, h = self.write_pair(Path(temp), {
                "terms": [
                    {"id": "a", "slug": "a", "headword": "A", "visibility": "approved_public"},
                    {"id": "a", "slug": "b", "headword": "B", "visibility": "approved_public"},
                ],
                "relations": [{"source": "a", "target": "missing"}],
                "versions": [{"termId": "missing"}],
            })
            result = audit(p, h)
            self.assertFalse(result["integrity"]["passed"])
            checks = {row["check"] for row in result["integrity"]["errors"]}
            self.assertIn("duplicate_ids", checks)
            self.assertIn("invalid_relation_endpoints", checks)
            self.assertIn("orphan_definition_versions", checks)

    def test_private_fields_and_nonpublic_rows_are_flagged(self):
        with tempfile.TemporaryDirectory() as temp:
            p, h = self.write_pair(Path(temp), {
                "terms": [{"id": "a", "slug": "a", "headword": "A", "visibility": "private",
                           "raw_notes": "never public"}],
                "relations": [], "versions": [],
            })
            result = audit(p, h)
            self.assertFalse(result["integrity"]["passed"])
            checks = {row["check"] for row in result["integrity"]["errors"]}
            self.assertIn("non_public_terms", checks)
            self.assertIn("private_field_hits", checks)


if __name__ == "__main__":
    unittest.main()
