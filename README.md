# Page Preflight

A small, dependency-free Python tool for reviewing static HTML before publishing a website.

Page Preflight is intended for independent web developers, small business website owners, and students who want quick feedback on common HTML issues without sending source code to a remote service.

**Status:** Initial release (0.1.0). Community adoption, downloads and external contributions have not yet been established.

## Features

- Checks for missing document language, title, meta description and viewport metadata.
- Flags image elements that omit the alt attribute, while allowing empty alt text for decorative images.
- Identifies duplicate element IDs.
- Flags HTTP links and selected HTTP-loaded resources for review.
- Provides line numbers for element-level findings, a readable terminal report and optional JSON.
- Reads local UTF-8 HTML files up to 5 MiB; no dependencies, network requests, accounts or telemetry.

## Getting started

Install Python 3.10 or later, download or clone this repository, and open a terminal in the project folder.

On Windows:

```powershell
py page_preflight.py example.html
py page_preflight.py example.html --json
py -m unittest -v
```

On macOS or Linux:

```sh
python3 page_preflight.py example.html
python3 page_preflight.py example.html --json
python3 -m unittest -v
```

The included example contains intentional issues. Expect findings about a missing meta description, missing image alt attribute, duplicate ID and HTTP link. To review your own page, replace `example.html` with the path to an exported HTML document.

Exit codes: 0 = no findings, 1 = findings to review, 2 = input or usage error. JSON results contain a finding code, message and line number (null for document-wide findings). This makes the command suitable for simple local checks and potential CI integration.

## Limitations

This is an advisory preflight tool, not a full HTML validator, SEO audit, security scanner or WCAG compliance checker. A clean report does not establish accessibility or safety. The parser does not execute JavaScript, render pages, fetch resources, evaluate styles, check accessible names or determine whether provided alt text is appropriate. It expects a full static HTML document, not a WordPress PHP template or URL. Some malformed markup and foreign-content elements can produce inaccurate findings; review every reported issue.

## Roadmap

Ideas for future releases (not yet implemented):

- Scan a directory of exported pages.
- Add configurable rules and Markdown reports.
- Improve handling of forms and semantic HTML.
- Add integration examples for static site and WordPress export workflows.
- Expand test coverage using community-reported examples.

## Contributing

Issue reports and focused pull requests are welcome. Include a minimal HTML example with no private data and explain the expected result. Run the tests before proposing a change. See CONTRIBUTING.md.

## License

MIT. See LICENSE.
