"""Shared helpers for the build: Content-Security-Policy handling for single-file apps."""
import base64
import hashlib
import re

CSP_META_RE = re.compile(
    r'(<meta\s+http-equiv="Content-Security-Policy"\s+content=")([^"]*)("\s*/?>)', re.I | re.S)
INLINE_SCRIPT_RE = re.compile(r'<script(?![^>]*\bsrc\s*=)[^>]*>(.*?)</script>', re.I | re.S)


def inline_script_hashes(html):
    out = []
    for m in INLINE_SCRIPT_RE.finditer(html):
        digest = hashlib.sha256(m.group(1).encode("utf-8")).digest()
        out.append("'sha256-" + base64.b64encode(digest).decode() + "'")
    return out


def parse_csp(policy):
    directives = []
    for part in policy.split(";"):
        bits = part.split()
        if bits:
            directives.append([bits[0].lower(), bits[1:]])
    return directives


def format_csp(directives):
    return "; ".join(" ".join([name] + values) for name, values in directives)


def get_csp(html):
    m = CSP_META_RE.search(html)
    if not m:
        raise ValueError("No Content-Security-Policy meta tag found")
    return parse_csp(re.sub(r"\s+", " ", m.group(2)).strip())


def set_csp(html, directives):
    return CSP_META_RE.sub(lambda m: m.group(1) + format_csp(directives) + m.group(3), html, count=1)


def set_directive(directives, name, values):
    for d in directives:
        if d[0] == name:
            d[1] = values
            return
    directives.append([name, values])


def get_directive(directives, name):
    for d in directives:
        if d[0] == name:
            return d[1]
    return None


def refresh_script_hashes(html):
    """If script-src lists sha256 hashes, replace them with the hashes of the page's current inline scripts."""
    csp = get_csp(html)
    script_src = get_directive(csp, "script-src")
    if script_src is None or not any(v.startswith("'sha256-") for v in script_src):
        return html
    kept = [v for v in script_src if not v.startswith("'sha256-")]
    seen = []
    for h in inline_script_hashes(html):
        if h not in seen:
            seen.append(h)
    set_directive(csp, "script-src", kept + seen)
    return set_csp(html, csp)
