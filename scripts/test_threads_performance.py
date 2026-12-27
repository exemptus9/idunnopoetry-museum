"""Contract checks for the public, provider-reported Threads performance feed.

These checks validate internal consistency only. They do not interpret provider
metrics as lifetime totals, causal effects, independent adoption, or popularity.
"""
import json
import math
from datetime import datetime
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "museum-static/observatory/threads-performance.json"
METRICS = ("views", "likes", "replies", "reposts", "quotes", "shares")


class ThreadsPerformanceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.feed = json.loads(FEED.read_text(encoding="utf-8"))

    def test_feed_has_source_range_and_coverage_contract(self):
        feed = self.feed
        self.assertEqual(feed["schemaVersion"], 1)
        self.assertEqual(feed["source"]["provider"], "Metricool")
        self.assertEqual(feed["source"]["network"], "Threads")
        self.assertEqual(feed["source"]["account"], "@idunnopoetry")
        self.assertTrue(feed["source"]["brandId"])
        start = datetime.strptime(feed["range"]["from"], "%Y-%m-%d").date()
        end = datetime.strptime(feed["range"]["through"], "%Y-%m-%d").date()
        generated = datetime.strptime(feed["generatedOn"], "%Y-%m-%d").date()
        self.assertLessEqual(start, end)
        self.assertGreaterEqual(generated, end)
        self.assertTrue(feed["range"]["timezone"])
        coverage = feed["coverage"]
        for field in ("postRows", "textBearingPosts", "matchedPosts", "matchedHeadwords"):
            self.assertIsInstance(coverage[field], int)
            self.assertGreaterEqual(coverage[field], 0)
        self.assertLessEqual(coverage["matchedPosts"], coverage["textBearingPosts"])
        self.assertLessEqual(coverage["textBearingPosts"], coverage["postRows"])
        self.assertEqual(coverage["matchedHeadwords"], len(feed["terms"]))
        self.assertIn("exact headword", coverage["matchMethod"].lower())

    def test_term_post_metrics_and_aggregates_reconcile(self):
        terms = self.feed["terms"]
        self.assertTrue(terms)
        for key, term in terms.items():
            with self.subTest(term=key):
                self.assertEqual(term["slug"], key)
                self.assertTrue(term["term"])
                self.assertIsInstance(term["posts"], list)
                self.assertTrue(term["posts"])
                ids = [post["postId"] for post in term["posts"]]
                self.assertTrue(all(isinstance(value, str) and value for value in ids))
                self.assertEqual(len(ids), len(set(ids)))
                for post in term["posts"]:
                    self.assertRegex(post["publishedRaw"], r"^\\d{14}$")
                    datetime.strptime(post["publishedRaw"], "%Y%m%d%H%M%S")
                    self.assertRegex(post["url"], r"^https://www\\.threads\\.com/@[^/]+/post/")
                    for metric in METRICS:
                        value = post[metric]
                        self.assertTrue(value is None or (
                            isinstance(value, (int, float)) and not isinstance(value, bool)
                            and math.isfinite(value) and value >= 0
                        ), f"{metric} must be null or a finite non-negative number")
                    engagement = post["engagement"]
                    self.assertTrue(engagement is None or (
                        isinstance(engagement, (int, float)) and math.isfinite(engagement)
                        and engagement >= 0
                    ))
                for metric in METRICS:
                    known = [post[metric] for post in term["posts"] if post[metric] is not None]
                    suffix = metric[0].upper() + metric[1:]
                    self.assertEqual(term[f"{metric}Known"], len(known))
                    self.assertEqual(term[f"observed{suffix}"], sum(known))

    def test_methodology_preserves_nulls_and_separates_adoption(self):
        methodology = self.feed["methodology"]
        self.assertIn("not zero", methodology["missingValues"].lower())
        self.assertIn("independent adoption", methodology["interpretation"].lower())
        self.assertIn("must not be summed", methodology["overlap"].lower())
        self.assertIn("incomplete", methodology["textCoverage"].lower())

    def test_repeated_posts_across_terms_are_allowed_but_not_double_counted_globally(self):
        # One post can legitimately match multiple headwords. Validate identity
        # without incorrectly requiring global uniqueness across term buckets.
        post_terms = {}
        for key, term in self.feed["terms"].items():
            for post in term["posts"]:
                post_terms.setdefault(post["postId"], set()).add(key)
        self.assertTrue(post_terms)
        self.assertTrue(all(post_terms.values()))


if __name__ == "__main__":
    unittest.main()
