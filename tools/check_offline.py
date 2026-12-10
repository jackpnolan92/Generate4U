#!/usr/bin/env python3
"""Offline/privacy check for the built site.  python3 tools/check_offline.py [docs]

Fails if any page could load anything from another website. It checks that:
  * every page has a Content-Security-Policy with default-src 'none' and connect-src 'none',
    and that the policy only ever allows the page itself, its own site, or inline/data content
    (so the browser blocks every outside request, even one added by mistake later);
  * no page markup, manifest or service worker points at another website for a resource.
Links a person clicks (for example the feedback page) are allowed; they are not loaded automatically.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import htmltools  # noqa: E402

ALLOWED_SOURCES = {"'none'", "'self'", "'unsafe-inline'", "'unsafe-eval'", "data:", "blob:", "file:"}
REMOTE = re.compile(r"^\s*(https?:)?//", re.I)
SCRIPT_BLOCK = re.compile(r"<script\b[^>]*>.*?</script>", re.I | re.S)
STYLE_BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style>", re.I | re.S)
RESOURCE_ATTR = re.compile(
    r"<(script|link|img|iframe|frame|embed|object|source|audio|video|track|input|image|use)\b[^>]*?"
    r"\b(src|href|data|poster|srcset|xlink:href)\s*=\s*[\"']?([^\"'\s>]+)", re.I | re.S)
CSS_URL = re.compile(r"(?:url\(\s*[\"']?|@import\s+[\"'])([^\"')\s]+)", re.I)


def check_html(path, text):
    problems = []
    try:
        csp = htmltools.get_csp(text)
    except ValueError:
        return ["%s: no Content-Security-Policy" % path]
    if htmltools.get_directive(csp, "default-src") != ["'none'"]:
        problems.append("%s: default-src must be 'none'" % path)
    if htmltools.get_directive(csp, "connect-src") != ["'none'"]:
        problems.append("%s: connect-src must be 'none'" % path)
    for name, values in csp:
        for v in values:
            if v not in ALLOWED_SOURCES and not v.startswith("'sha256-"):
                problems.append("%s: CSP %s allows %s" % (path, name, v))
    markup = SCRIPT_BLOCK.sub("", text)
    for m in RESOURCE_ATTR.finditer(markup):
        if REMOTE.match(m.group(3)):
            problems.append("%s: <%s %s=%s> loads from another site" % (path, m.group(1), m.group(2), m.group(3)))
    for block in STYLE_BLOCK.findall(markup):
        for url in CSS_URL.findall(block):
            if REMOTE.match(url):
                problems.append("%s: CSS loads %s" % (path, url))
    return problems


def check(root):
    root = pathlib.Path(root)
    problems = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.suffix == ".html":
            problems += check_html(rel, path.read_text(encoding="utf-8"))
        elif path.suffix == ".webmanifest":
            data = json.loads(path.read_text(encoding="utf-8"))
            for value in [data.get("start_url", ""), data.get("scope", "")] + [i["src"] for i in data.get("icons", [])]:
                if REMOTE.match(value):
                    problems.append("%s: points at %s" % (rel, value))
        elif path.name == "sw.js":
            if re.search(r"https?://", path.read_text(encoding="utf-8")):
                problems.append("%s: service worker mentions a web address" % rel)
    return problems


if __name__ == "__main__":
    found = check(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / "docs")
    for p in found:
        print("FAIL " + p)
    print("offline check: %s" % ("FAILED" if found else "passed"))
    sys.exit(1 if found else 0)
