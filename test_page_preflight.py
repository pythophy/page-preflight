import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from page_preflight import check_html, check_file, main

CLEAN = """<!doctype html>
<html lang="en"><head><title>Sample shop</title>
<meta name="description" content="An example shop">
<meta name="viewport" content="width=device-width, initial-scale=1">
</head><body><img src="logo.png" alt="Sample shop">
<img src="pattern.png" alt=""><a href="https://example.com">Example</a></body></html>"""


class PreflightTests(unittest.TestCase):
    def codes(self, html):
        return [f.code for f in check_html(html)]

    def test_clean_document(self):
        self.assertEqual([], check_html(CLEAN))

    def test_missing_document_metadata(self):
        self.assertEqual(
            ["HTML_ROOT", "HTML_LANG", "PAGE_TITLE", "META_DESCRIPTION", "META_VIEWPORT"],
            self.codes("<p>Fragment</p>"),
        )

    def test_blank_metadata(self):
        html = '<html lang=" "><head><title> </title><meta name="description" content=""></head></html>'
        self.assertIn("HTML_LANG", self.codes(html))
        self.assertIn("PAGE_TITLE", self.codes(html))
        self.assertIn("META_DESCRIPTION", self.codes(html))

    def test_missing_alt_and_line(self):
        findings = check_html(CLEAN.replace("<img src=\"logo.png\" alt=\"Sample shop\">", '<img src="logo.png">'))
        self.assertEqual(["IMG_ALT"], [f.code for f in findings])
        self.assertEqual(5, findings[0].line)

    def test_decorative_images_are_allowed(self):
        self.assertNotIn("IMG_ALT", self.codes(CLEAN))

    def test_duplicate_ids(self):
        html = CLEAN.replace("</body>", '<p id="x"></p><p id="x"></p></body>')
        self.assertEqual(["DUPLICATE_ID"], self.codes(html))

    def test_http_links_and_resources(self):
        html = CLEAN.replace("https://example.com", " HTTP://example.com")
        html = html.replace('src="logo.png"', 'src="http://example.com/logo.png"')
        self.assertEqual(["HTTP_RESOURCE", "HTTP_LINK"], self.codes(html))

    def test_http_stylesheet(self):
        html = CLEAN.replace("</head>", '<link rel="stylesheet" href="http://example.com/style.css"></head>')
        self.assertEqual(["HTTP_RESOURCE"], self.codes(html))

    def test_comments_and_script_contents_not_elements(self):
        html = CLEAN.replace("</body>", '<!-- <img> --><script>const x = "<img>";</script></body>')
        self.assertEqual([], self.codes(html))

    def test_svg_title_does_not_count(self):
        html = CLEAN.replace("<title>Sample shop</title>", "").replace("</body>", "<svg><title>Icon</title></svg></body>")
        self.assertIn("PAGE_TITLE", self.codes(html))

    def test_cli_clean_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.html"
            path.write_text(CLEAN, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(0, main([str(path), "--json"]))
            self.assertEqual(0, json.loads(output.getvalue())["count"])

    def test_cli_findings_json_and_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.html"
            path.write_text("<p>Missing metadata</p>", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(1, main([str(path), "--json"]))
            self.assertEqual(5, json.loads(output.getvalue())["count"])

    def test_cli_bad_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(2, main([str(Path(tmp) / "missing.html")]))

    def test_bounded_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "large.html"
            path.write_bytes(b"12345")
            with patch("page_preflight.MAX_BYTES", 4):
                with self.assertRaisesRegex(ValueError, "exceeds"):
                    check_file(path)

    def test_invalid_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.html"
            path.write_bytes(b"\xff")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(2, main([str(path)]))


if __name__ == "__main__":
    unittest.main()
