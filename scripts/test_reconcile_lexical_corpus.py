import csv
import json
import sys
import tempfile
import unicodedata
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile_lexical_corpus as rec  # noqa: E402

PUBLIC_PATH = Path(__file__).resolve().parents[1] / "museum-static/observatory/public.json"


def _sample_public():
    return {
        "schemaVersion": 1,
        "terms": [
            {
                "id": "lex-alpha",
                "slug": "alpha",
                "headword": "Café-Echo",
                "term": "Café-Echo",
                "definition": "A lingering resonance heard twice.",
                "stage": "forge",
                "visibility": "approved_public",
                "formation": "",
                "roots": [],
                "authorship": "origin_undetermined",
                "earliestVerifiedDate": None,
                "definitionStatus": "working_definition",
                "witnesses": [{"label": "Note 1"}],
                "corpus": [],
                "review": {"state": "open", "flags": ["author_decision"]},
            },
            {
                "id": "lex-beta",
                "slug": "beta",
                "headword": "Stillword",
                "term": "Stillword",
                "definition": "",
                "stage": "forge",
                "visibility": "approved_public",
                "formation": "",
                "roots": [],
                "authorship": "origin_undetermined",
                "earliestVerifiedDate": None,
                "definitionStatus": "awaiting_definition",
                "witnesses": [],
                "corpus": [],
                "review": {"state": "open", "flags": ["definition_needed", "source_needed"]},
            },
            {
                "id": "lex-gamma",
                "slug": "gamma",
                "headword": "Clearterm",
                "term": "Clearterm",
                "definition": "A fully attested synthetic control entry.",
                "stage": "lexicon",
                "visibility": "approved_public",
                "formation": "clear + term",
                "roots": ["clear", "term"],
                "pronunciation": "/klɪərtɜːrm/",
                "authorship": "author_reported",
                "earliestVerifiedDate": "2024-01-01",
                "definitionStatus": "author_supplied",
                "witnesses": [{"label": "Journal"}],
                "corpus": [{"id": "c1"}],
                "review": {
                    "state": "resolved",
                    "flags": [],
                    "lastReviewedAt": "2026-12-20",
                },
            },
        ],
        "relations": [],
        "versions": [
            {"termId": "lex-alpha", "version": 1, "definition": "A lingering resonance heard twice."}
        ],
    }


class ReconcileLexicalCorpusTests(unittest.TestCase):
    def test_real_public_snapshot_read_only_and_deterministic(self):
        before = PUBLIC_PATH.read_bytes()
        r1 = rec.reconcile_and_rank(
            public_path=PUBLIC_PATH, as_of=date(2026, 12, 27), page_size=12
        )
        r2 = rec.reconcile_and_rank(
            public_path=PUBLIC_PATH, as_of=date(2026, 12, 27), page_size=12
        )
        after = PUBLIC_PATH.read_bytes()
        self.assertEqual(before, after)
        self.assertEqual(r1["summary"]["publicTermCount"], 225)
        self.assertEqual(r1["summary"]["publicVersionCount"], 335)
        self.assertEqual(r1["summary"]["publicRelationCount"], 33)
        self.assertFalse(r1["summary"]["archiveSupplied"])
        self.assertEqual(r1["queue"], r2["queue"])
        self.assertEqual(len(r1["records"]), 225)
        self.assertEqual(r1["records"][0]["rank"], 1)
        self.assertEqual(r1["records"][0]["page"], 1)
        self.assertEqual(r1["records"][12]["page"], 2)
        self.assertTrue(all(r["ownerDecision"] == "pending" for r in r1["records"]))
        self.assertTrue(all(r["primaryBucket"] in rec.VALID_BUCKETS for r in r1["records"]))

    def test_page_size_10_and_filter_validation(self):
        r10 = rec.reconcile_and_rank(
            public_path=PUBLIC_PATH,
            as_of=date(2026, 12, 27),
            page_size=10,
            queue_filter="fill_blanks",
        )
        self.assertEqual(r10["records"][9]["page"], 1)
        self.assertEqual(r10["records"][10]["page"], 2)
        self.assertEqual(r10["summary"]["filteredQueueCount"], 67)
        with self.assertRaises(ValueError):
            rec.reconcile_and_rank(public_path=PUBLIC_PATH, page_size=15)
        with self.assertRaises(ValueError):
            rec.reconcile_and_rank(public_path=PUBLIC_PATH, queue_filter="invalid")

    def test_json_archive_reconciliation_unicode_conflicts_and_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pub_path = tmp_path / "public.json"
            arc_path = tmp_path / "archive.json"
            pub_path.write_text(json.dumps(_sample_public()), encoding="utf-8")

            nfd_headword = unicodedata.normalize("NFD", "café-echo")
            archive_payload = {
                "rows": [
                    {
                        "id": "wa-1",
                        "headword": nfd_headword,
                        "status": "draft",
                        "definition": "A synthetic archive gloss awaiting review.",
                        "notes": "preserve-verbatim-value",
                    },
                    {
                        "id": "wa-2",
                        "headword": "Still word",
                        "status": "public",
                        "definition": "",
                    },
                    {
                        "id": "wa-3",
                        "headword": "ArchiveOnlyTerm",
                        "status": "draft",
                        "definition": "Only in archive.",
                    },
                ]
            }
            arc_path.write_text(json.dumps(archive_payload), encoding="utf-8")

            report = rec.reconcile_and_rank(
                public_path=pub_path,
                archive_path=arc_path,
                as_of=date(2026, 12, 27),
                stale_days=90,
            )
            summary = report["summary"]
            self.assertEqual(summary["archiveRowCount"], 3)
            self.assertEqual(summary["statusConflictCount"], 1)
            self.assertEqual(summary["archiveOnlyCount"], 2)

            conflict = report["statusConflicts"][0]
            self.assertEqual(conflict["termId"], "lex-alpha")
            self.assertEqual(conflict["archiveId"], "wa-1")
            self.assertEqual(conflict["archiveStatus"], "draft")
            self.assertEqual(conflict["publicVisibility"], "approved_public")
            self.assertEqual(conflict["ownerDecision"], "pending")

            by_id = {r["id"]: r for r in report["records"]}
            alpha = by_id["lex-alpha"]
            self.assertEqual(alpha["primaryBucket"], "resolve_conflicts")
            self.assertEqual(alpha["rank"], 1)
            self.assertEqual(
                alpha["originalArchiveRecords"][0]["notes"], "preserve-verbatim-value"
            )
            self.assertEqual(alpha["ownerDecision"], "pending")

            beta = by_id["lex-beta"]
            self.assertEqual(beta["matchStatus"], "public_only")
            self.assertIn("fill_blanks", beta["buckets"])
            self.assertIn("verify_source", beta["buckets"])

            near = [
                g for g in report["nearMatchCandidates"] if g["sourceId"] == "lex-beta"
            ]
            self.assertEqual(len(near), 1)
            self.assertEqual(near[0]["candidates"][0]["id"], "wa-2")
            self.assertEqual(near[0]["candidates"][0]["matchBasis"], "same_alphanumeric_form")

            gamma = by_id["lex-gamma"]
            self.assertEqual(gamma["primaryBucket"], "complete")
            self.assertEqual(gamma["priorityScore"], 0)

    def test_csv_archive_duplicates_stale_review_and_safe_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pub = _sample_public()
            pub["terms"][2]["review"]["lastReviewedAt"] = "2026-01-01"
            pub_path = tmp_path / "public.json"
            arc_path = tmp_path / "archive.csv"
            out_dir = tmp_path / "out"
            pub_path.write_text(json.dumps(pub), encoding="utf-8")

            with arc_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle, fieldnames=["id", "word", "status", "definition", "roots"]
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "id": "wa-a",
                        "word": "Clearterm",
                        "status": "public",
                        "definition": "A fully attested synthetic control entry.",
                        "roots": "clear,term",
                    }
                )
                writer.writerow(
                    {
                        "id": "wa-b",
                        "word": "clearterm",
                        "status": "public",
                        "definition": "Second duplicate row.",
                        "roots": "clear,term",
                    }
                )

            report = rec.reconcile_and_rank(
                public_path=pub_path,
                archive_path=arc_path,
                as_of=date(2026, 12, 27),
                stale_days=90,
            )
            self.assertEqual(report["summary"]["duplicateArchiveHeadwords"], 1)
            gamma = {r["id"]: r for r in report["records"]}["lex-gamma"]
            codes = {r["code"] for r in gamma["reasons"]}
            self.assertIn("duplicate_headword", codes)
            self.assertIn("stale_review", codes)

            written = rec.write_outputs(report, out_dir, pub_path, arc_path)
            self.assertTrue(Path(written["json"]).exists())
            self.assertTrue(Path(written["csv"]).exists())
            self.assertTrue(Path(written["markdown"]).exists())
            with Path(written["csv"]).open(encoding="utf-8") as handle:
                csv_rows = list(csv.DictReader(handle))
            self.assertEqual(len(csv_rows), 3)
            self.assertTrue(all(row["owner_decision"] == "pending" for row in csv_rows))
            md_text = Path(written["markdown"]).read_text(encoding="utf-8")
            self.assertIn("First Speed Mode page", md_text)

    def test_refuses_to_overwrite_protected_catalog_file(self):
        with self.assertRaises(ValueError):
            rec._assert_safe_output_path(PUBLIC_PATH, rec.PROTECTED_FILENAMES)


if __name__ == "__main__":
    unittest.main()
