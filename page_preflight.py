"""Lightweight local HTML preflight checks. Python 3.10+, standard library only."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path

MAX_BYTES = 5 * 1024 * 1024


@dataclass(frozen=True)
class Finding:
    code: str
    line: int | None
    message: str


class PreflightParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.findings: list[Finding] = []
        self.has_html = False
        self.has_lang = False
        self.has_title = False
        self.has_description = False
        self.has_viewport = False
        self.in_head = False
        self.in_title = False
        self.ids: set[str] = set()

    def add(self, code: str, message: str) -> None:
        self.findings.append(Finding(code, self.getpos()[0], message))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        fields = {name: value or "" for name, value in attrs}
        if tag == "html":
            self.has_html = True
            self.has_lang |= bool(fields.get("lang", "").strip())
        elif tag == "head":
            self.in_head = True
        elif tag == "body":
            self.in_head = False
            self.in_title = False
        elif tag == "title" and self.in_head:
            self.in_title = True
        elif tag == "meta" and self.in_head:
            name = fields.get("name", "").strip().lower()
            content = fields.get("content", "").strip()
            if name == "description":
                self.has_description |= bool(content)
            if name == "viewport":
                self.has_viewport |= bool(content)

        if tag == "img" and "alt" not in fields:
            self.add("IMG_ALT", "Image lacks an alt attribute. Use meaningful alt text, or alt=\"\" for a decorative image.")
        element_id = fields.get("id", "")
        if element_id:
            if element_id in self.ids:
                self.add("DUPLICATE_ID", f"Duplicate element ID: {element_id!r}.")
            self.ids.add(element_id)
        if tag in {"a", "area"} and re.match(r"^http:", fields.get("href", "").strip(), re.I):
            self.add("HTTP_LINK", "Link uses HTTP. Check whether an HTTPS destination is available.")
        if tag in {"script", "img", "iframe", "audio", "video", "source"}:
            if re.match(r"^http:", fields.get("src", "").strip(), re.I):
                self.add("HTTP_RESOURCE", "Resource uses HTTP and may be blocked on an HTTPS page.")
        if tag == "link" and "stylesheet" in fields.get("rel", "").lower().split():
            if re.match(r"^http:", fields.get("href", "").strip(), re.I):
                self.add("HTTP_RESOURCE", "Stylesheet uses HTTP and may be blocked on an HTTPS page.")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        elif tag == "head":
            self.in_head = False
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title and data.strip():
            self.has_title = True

    def report(self) -> list[Finding]:
        document_findings = []
        if not self.has_html:
            document_findings.append(Finding("HTML_ROOT", None, "No explicit html element found. Check whether this is a complete document."))
        if not self.has_lang:
            document_findings.append(Finding("HTML_LANG", None, "Set the document language on the html element."))
        if not self.has_title:
            document_findings.append(Finding("PAGE_TITLE", None, "Provide a nonempty title in the document head."))
        if not self.has_description:
            document_findings.append(Finding("META_DESCRIPTION", None, "Consider adding a descriptive meta description in the head."))
        if not self.has_viewport:
            document_findings.append(Finding("META_VIEWPORT", None, "Consider adding a viewport meta tag for mobile rendering."))
        return document_findings + self.findings


def check_html(source: str) -> list[Finding]:
    parser = PreflightParser()
    parser.feed(source)
    parser.close()
    return parser.report()


def check_file(path: Path) -> list[Finding]:
    if not path.is_file() or path.suffix.lower() not in {".html", ".htm"}:
        raise ValueError("Choose a local .html or .htm file.")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("File exceeds the 5 MiB limit.")
    return check_html(raw.decode("utf-8-sig"))


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(description="Check one local UTF-8 HTML document for common preflight issues.")
    cli.add_argument("file", type=Path, help="Local .html or .htm file")
    cli.add_argument("--json", action="store_true", help="Output machine-readable findings")
    args = cli.parse_args(argv)
    try:
        findings = check_file(args.file)
    except (OSError, ValueError, RecursionError) as error:
        print(f"page-preflight: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"file": str(args.file), "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Page Preflight: {str(args.file)!r}")
        for item in findings:
            location = f"line {item.line}" if item.line is not None else "document"
            # Escaping nonprintable characters avoids terminal control sequences in input.
            message = "".join(c if c.isprintable() else repr(c)[1:-1] for c in item.message)
            print(f"  [{item.code}] {location}: {message}")
        print(f"{len(findings)} finding(s). Review manually; this is not a compliance audit.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
