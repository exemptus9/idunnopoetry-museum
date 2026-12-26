#!/usr/bin/env python3
"""Audit public social metadata and every local preview asset before deployment."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import unittest

ROOT = Path(__file__).resolve().parents[1] / "museum-static"
BASE = "https://exemptus9.github.io/idunnopoetry-museum/"
REQUIRED = {
    "index.html": "assets/idp-museum-og-v3.28.svg",
    "observatory/index.html": "observatory/social/observatory.png",
    "atlas/index.html": "assets/brand/atlas/share.png",
    "projects/index.html": "assets/brand/constellation/share.png",
    "canon/index.html": "assets/brand/continuity/share.png",
}


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.duplicates = []

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        values = dict(attrs)
        key = values.get("property") or values.get("name")
        if not key:
            return
        if key in self.meta:
            self.duplicates.append(key)
        self.meta[key] = values.get("content", "")


def local_asset(url):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or parts.netloc != "exemptus9.github.io":
        return None
    prefix = "/idunnopoetry-museum/"
    if not parts.path.startswith(prefix):
        return None
    return ROOT / parts.path[len(prefix):]


class SocialMetadataTests(unittest.TestCase):
    def test_required_public_destinations_have_complete_preview_metadata(self):
        for page, asset in REQUIRED.items():
            with self.subTest(page=page):
                path = ROOT / page
                self.assertTrue(path.is_file(), f"Missing public page: {page}")
                parser = Metadata()
                parser.feed(path.read_text(encoding="utf-8"))
                meta = parser.meta
                self.assertTrue(meta.get("og:title"), f"{page}: missing og:title")
                self.assertTrue(meta.get("og:description"), f"{page}: missing og:description")
                self.assertTrue(meta.get("og:url"), f"{page}: missing og:url")
                self.assertTrue(meta.get("og:image"), f"{page}: missing og:image")
                self.assertEqual(meta.get("og:image"), meta.get("twitter:image"), f"{page}: crawler images disagree")
                self.assertEqual(meta.get("twitter:card"), "summary_large_image", f"{page}: wrong Twitter card")
                self.assertTrue(meta.get("og:image:alt"), f"{page}: missing accessible image description")
                self.assertTrue((ROOT / asset).is_file(), f"{page}: missing required image {asset}")
                self.assertFalse(parser.duplicates, f"{page}: duplicate metadata keys {parser.duplicates}")

    def test_every_local_social_image_reference_resolves(self):
        failures = []
        for page in ROOT.rglob("*.html"):
            parser = Metadata()
            try:
                parser.feed(page.read_text(encoding="utf-8"))
            except UnicodeDecodeError:
                failures.append(f"{page}: invalid UTF-8")
                continue
            image = parser.meta.get("og:image")
            if not image:
                continue
            asset = local_asset(image)
            if asset is not None and not asset.is_file():
                failures.append(f"{page.relative_to(ROOT)} -> missing {asset.relative_to(ROOT)}")
        self.assertEqual(failures, [], "\\n".join(failures))


if __name__ == "__main__":
    unittest.main()
